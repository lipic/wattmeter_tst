import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import WiredStations
collect()
FAST = 1
ECO = 0
MIN_EVSE_CURRENT = 6
EVSE_START_MARGIN = 2
EVSE_RESTART_HOLD_CYCLES = 20
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self.evse_interface = evse
  self.data_layer = DataLayer()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._wifi = wifi
  self._stations = None
  self._wired = WiredStations()
  self.optional_ms = 0
  self.regulation_lock = False
  self.lock_counter = 0
  self.__regulation_delay = 0
  self.__cnt_current = 0
  self.__request_current = 0
  self.__last_charge_mode = self.setting.config['chargeMode']
  self.__last_written = {}
  self.__active_evse = 0
  self.__restart_hold = 0
  self.__last_lock = False
  self.__last_delay = 0
  self.__meter_lost = False
  self.__unconfirmed = False
  self.__telemetry_revision = None
  self.__telemetry_at = None
  self.__balance_source = 'balance'
  self.logger = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self.logger.setLevel(ulogging.DEBUG)
  else:
   self.logger.setLevel(ulogging.INFO)
 def stations(self):
  if self._stations is None:
   from main.evse_wifi import WifiStations
   self._stations = WifiStations(self._wifi, self.setting)
  return self._stations
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self.data_layer.data.items()}
  data['EVSE_RS485'] = self._wired.snapshot(self.setting.links)
  if self.__telemetry_at is not None:
   age = time.ticks_diff(time.ticks_ms(), self.__telemetry_at)
   if self.setting.revision != self.__telemetry_revision or not 0 <= age < self._stations.lease_ms:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  return data
 async def evse_handler(self):
  self.optional_ms = 0
  self.__check_charge_mode_change()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  revision = self.setting.revision
  status = ['FAILED_READ'] * count
  wifi = {}
  self.data_layer.resize(count)
  self._wired.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self.data_layer.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self.__read_evse_data(1000, 3, _id=i + 1)
   except Exception as e:
    self.logger.info('evse_handler with ID: {} has error: {}'.format(i + 1, e))
   vehicle = self.data_layer.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._wired.observe(i + 1, vehicle)
  wifi_lost = False
  if wifi:
   sample_start = time.ticks_ms()
   readings = await self.stations().read_all(wifi, revision)
   for number in wifi:
    if readings.get(number) is None:
     self.data_layer.failed(number, True)
     wifi_lost = True
    else:
     self.data_layer.received(number, readings[number])
     status[number - 1] = 'SUCCESS_READ'
  if revision != self.setting.revision:
   self.__reset_regulation()
   return 'EVSE config changed'
  charging_enabled = self.setting.config['sw,ENABLE CHARGING'] == '1'
  hdo_mode = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == ECO
  balancing = self.setting.config['sw,ENABLE BALANCING'] == '1'
  meter_needed = charging_enabled and (hdo_mode or balancing)
  hold = self._stations is not None and self._stations.holding()
  group_lost = bool(wifi) and (self.__unconfirmed or any((s != 'SUCCESS_READ' for s in status)))
  meter_ok = self.wattmeter.data_valid() and (not (meter_needed and group_lost)) and (not hold)
  if meter_ok:
   if self.__meter_lost:
    self.logger.info('Regulation data OK again, restarting from 0 A')
    self.__meter_lost = False
   current = self.balancingEvseCurrent()
  else:
   if not self.__meter_lost:
    self.logger.info('Regulation paused (meter, EVSE or changed station), reset')
    self.__meter_lost = True
   self.__reset_regulation()
   current = 0
  hdo_max_current = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if hdo_max_current > current:
   hdo_max_current = current
  contribution = None
  if meter_needed and (not meter_ok):
   contribution = [0] * self.data_layer.data['NUMBER_OF_EVSE']
  elif charging_enabled:
   if hdo_mode:
    if self.wattmeter.data_layer.data['A'] != 1:
     hdo_max_current = 0
    contribution = self.current_evse_contribution(hdo_max_current)
   elif balancing:
    contribution = self.current_evse_contribution(current)
  write_errors = []
  limits = {}
  for i in range(0, self.data_layer.data['NUMBER_OF_EVSE']):
   if self.setting.revision != revision:
    self.__reset_regulation()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self.logger.isEnabledFor(ulogging.DEBUG):
      self.logger.debug('EVSE{} SKIP zapis, read status={}'.format(i + 1, status[i]))
     continue
    if hold or (meter_needed and (not meter_ok)):
     write_current = 0
     source = 'EVSE-HOLD' if hold or group_lost else 'METER-ERR'
    elif charging_enabled:
     if hdo_mode:
      write_current = contribution[i]
      source = 'HDO'
     elif balancing:
      write_current = contribution[i]
      source = 'BALANCE'
     else:
      write_current = self.setting.get_evse_current(i + 1)
      source = 'MANUAL'
    else:
     write_current = 0
     source = 'CHARGING-OFF'
    self.__log_write(i + 1, write_current, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self.__balance_source
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (write_current, reason)
     continue
    async with self.evse_interface as e:
     await e.writeEvseRegister(1000, [write_current], i + 1)
   except Exception as e:
    write_errors.append('ID {}: {}'.format(i + 1, e))
  self.__unconfirmed = bool(wifi and write_errors)
  if limits:
   self.__unconfirmed = True
   confirmed = await self.stations().write_all(limits, revision)
   if self.setting.revision != revision:
    self.__reset_regulation()
    return 'EVSE config changed'
   for number in limits:
    result = confirmed.get(number)
    self.data_layer.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self.data_layer.failed(number, True)
     write_errors.append('EVSE {} Wi-Fi'.format(number))
   self.__telemetry_revision = revision
   self.__telemetry_at = sample_start
   self.__unconfirmed = bool(write_errors)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._wired.poll(self.evse_interface, self.setting, revision)
   self.optional_ms = time.ticks_diff(time.ticks_ms(), start)
  if wifi_lost:
   write_errors.append('Wi-Fi EVSE unavailable')
  if write_errors:
   raise Exception('evse_handler error: {}'.format('; '.join(write_errors)))
  return 'Read: {}'.format(status)
 def __log_write(self, evse_id, current, source):
  state = self.__data_at('EV_STATE', evse_id)
  cfg = self.__data_at('ACTUAL_CONFIG_CURRENT', evse_id)
  out = self.__data_at('ACTUAL_OUTPUT_CURRENT', evse_id)
  last = self.__last_written.get(evse_id)
  if last != current:
   self.__last_written[evse_id] = current
   if last is not None and (last == 0) != (current == 0):
    self.logger.info('EVSE{} {} {}A->{}A [{}] ev_state={} cfg={} out={} req={} lock={}/{} delay={}'.format(evse_id, 'START' if current > 0 else 'STOP', last, current, source, state, cfg, out, self.__request_current, self.regulation_lock, self.lock_counter, self.__regulation_delay))
   else:
    self.logger.info('EVSE{} SET {}A->{}A [{}] ev_state={} cfg={} out={}'.format(evse_id, last, current, source, state, cfg, out))
  elif self.logger.isEnabledFor(ulogging.DEBUG):
   self.logger.debug('EVSE{} HOLD {}A [{}] ev_state={} cfg={} out={}'.format(evse_id, current, source, state, cfg, out))
 def __data_at(self, key, evse_id):
  if len(self.data_layer.data[key]) >= evse_id:
   return self.data_layer.data[key][evse_id - 1]
  return 0
 def __check_charge_mode_change(self):
  charge_mode = self.setting.config['chargeMode']
  if charge_mode != self.__last_charge_mode:
   self.logger.info('Charge mode changed from {} to {}, regulation reset'.format(self.__last_charge_mode, charge_mode))
   self.__last_charge_mode = charge_mode
   self.__reset_regulation()
 def __reset_regulation(self):
  self.__request_current = 0
  self.__cnt_current = 0
  self.__regulation_delay = 0
  self.regulation_lock = False
  self.lock_counter = 0
  self.__active_evse = 0
  self.__restart_hold = 0
 async def __read_evse_data(self, reg, length, _id):
  try:
   async with self.evse_interface as e:
    receive_data = await e.readEvseRegister(reg, length, _id)
   if reg == 1000 and isinstance(receive_data, (bytes, bytearray)) and (len(receive_data) == 6):
    self.data_layer.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self.data_layer.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self.data_layer.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def balancingEvseCurrent(self):
  delta = 0
  i1 = self.wattmeter.data_layer.data['I1']
  if i1 > 32767:
   i1 -= 65536
  i2 = self.wattmeter.data_layer.data['I2']
  if i2 > 32767:
   i2 -= 65536
  i3 = self.wattmeter.data_layer.data['I3']
  if i3 > 32767:
   i3 -= 65536
  max_current = int(round(max(i1, i2, i3) / 100.0))
  sum_current = i1 + i2 + i3
  avg_current = int(round(sum_current / 300))
  grid_assist = int(self.setting.config['in,PV-GRID-ASSIST-A'])
  if grid_assist == 0:
   grid_assist = -1
  hdo = False
  if 1 == self.wattmeter.data_layer.data['A'] and 1 == int(self.setting.config['sw,WHEN AC IN: CHARGING']):
   hdo = True
  if self.setting.config['btn,PHOTOVOLTAIC'] == '1' and hdo == False and (int(self.setting.config['chargeMode']) == ECO):
   delta = grid_assist - int(round(i1 / 100.0))
   delta_src = 'PV-L1'
  elif self.setting.config['btn,PHOTOVOLTAIC'] == '2' and hdo == False and (int(self.setting.config['chargeMode']) == ECO):
   delta = grid_assist - avg_current
   delta_src = 'PV-AVG'
  else:
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - max_current
   delta_src = 'GRID'
  if max_current > int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']):
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - max_current
   delta_src = 'GRID-OVERLOAD'
  self.__balance_source = 'solar' if delta_src.startswith('PV-') else 'grid'
  req_before = self.__request_current
  branch = 'IDLE'
  self.__cnt_current = self.__cnt_current + 1
  breaker = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if breaker * 0.5 + delta < 0:
   self.__request_current = 0
   if self.__regulation_delay == 0:
    self.logger.info('BAL PANIC-STOP: delta={} breaker={} -> request=0'.format(delta, breaker))
   branch = 'PANIC-STOP'
   self.__regulation_delay = 1
  if delta < 0 and self.__cnt_current % 2 == 0:
   if '0' == self.setting.config['btn,PHOTOVOLTAIC']:
    self.regulation_lock = True
    self.lock_counter = 1
    self.__request_current = self.__request_current + delta
    branch = 'DOWN-STEP(delta)'
   else:
    self.__request_current = self.__request_current - 1
    branch = 'DOWN-1'
    if self.__request_current < 6:
     self.regulation_lock = True
     self.lock_counter = 1
     branch = 'DOWN-1+LOCK(req<6)'
   self.__cnt_current = 0
  elif self.__regulation_delay > 0:
   self.__request_current = 0
   self.__cnt_current = 0
   branch = 'DELAY-HOLD-0'
  elif not self.regulation_lock and self.__cnt_current % 3 == 0 and (delta >= (1 if delta_src.startswith('GRID') else 0)):
   if delta >= 6 and self.check_if_ev_is_connected():
    self.__request_current = self.__request_current + 1
    branch = 'UP-connected'
   elif self.check_if_ev_is_charging():
    self.__request_current = self.__request_current + 1
    branch = 'UP-charging'
   else:
    branch = 'UP-BLOCKED'
   self.__cnt_current = 0
  if self.__cnt_current >= 3:
   self.__cnt_current = 0
  if self.lock_counter >= 30:
   self.lock_counter = 0
   self.regulation_lock = False
  if self.regulation_lock == True or self.lock_counter > 0:
   self.lock_counter = self.lock_counter + 1
  if self.__regulation_delay > 0:
   self.__regulation_delay = self.__regulation_delay + 1
  if self.setting.config['btn,PHOTOVOLTAIC'] == '0':
   if self.__regulation_delay > 60:
    self.__regulation_delay = 0
  elif self.__regulation_delay > 10:
   self.__regulation_delay = 0
  total_limit = 0
  for i in range(0, self.data_layer.data['NUMBER_OF_EVSE']):
   total_limit += self.setting.get_evse_current(i + 1)
  if self.__request_current > total_limit:
   branch = branch + '+CAP'
   self.__request_current = total_limit
  if self.__request_current < 0:
   self.__request_current = 0
  if self.regulation_lock != self.__last_lock:
   self.logger.info('BAL LOCK {} -> {} (lock_counter={}, req={}, delta={})'.format(self.__last_lock, self.regulation_lock, self.lock_counter, self.__request_current, delta))
   self.__last_lock = self.regulation_lock
  if (self.__regulation_delay > 0) != (self.__last_delay > 0):
   self.logger.info('BAL DELAY {} -> {} (req={}, delta={})'.format(self.__last_delay, self.__regulation_delay, self.__request_current, delta))
  self.__last_delay = self.__regulation_delay
  if req_before != self.__request_current:
   self.logger.info('BAL REQ {}A -> {}A [{}] src={} delta={} I=({}/{}/{})A max={} avg={} hdo={} pv={} mode={} limit={} lock={}/{} delay={}'.format(req_before, self.__request_current, branch, delta_src, delta, int(round(i1 / 100.0)), int(round(i2 / 100.0)), int(round(i3 / 100.0)), max_current, avg_current, hdo, self.setting.config['btn,PHOTOVOLTAIC'], self.setting.config['chargeMode'], total_limit, self.regulation_lock, self.lock_counter, self.__regulation_delay))
  elif self.logger.isEnabledFor(ulogging.DEBUG):
   self.logger.debug('BAL req={}A [{}] src={} delta={} I=({}/{}/{})A max={} avg={} conn={} chrg={} cnt={} lock={}/{} delay={}'.format(self.__request_current, branch, delta_src, delta, int(round(i1 / 100.0)), int(round(i2 / 100.0)), int(round(i3 / 100.0)), max_current, avg_current, self.check_if_ev_is_connected(), self.check_if_ev_is_charging(), self.__cnt_current, self.regulation_lock, self.lock_counter, self.__regulation_delay))
  return self.__request_current
 def __update_active_evse(self, current, connected):
  if self.__restart_hold > 0:
   self.__restart_hold -= 1
  active = self.__active_evse
  reason = 'KEEP'
  if active > connected:
   active = connected
   reason = 'CLAMP-connected({})'.format(connected)
  possible = int(current // MIN_EVSE_CURRENT)
  if possible > connected:
   possible = connected
  if possible < active:
   if active > 1:
    self.__restart_hold = EVSE_RESTART_HOLD_CYCLES
   active = possible
   reason = 'DOWN'
  elif possible > active:
   if active == 0:
    active = 1
    reason = 'UP-FIRST'
   else:
    need = MIN_EVSE_CURRENT * (active + 1) + EVSE_START_MARGIN
    if self.__restart_hold > 0:
     reason = 'UP-BLOCKED-HOLD'
    elif current < need:
     reason = 'UP-BLOCKED-MARGIN'
    else:
     active += 1
     reason = 'UP'
  self.__active_evse = active
  return (active, reason)
 def current_evse_contribution(self, current):
  connected = []
  for i in range(0, self.data_layer.data['NUMBER_OF_EVSE']):
   if self.__data_at('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  active_before = self.__active_evse
  active, reason = self.__update_active_evse(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  contribution_current = [0] * self.data_layer.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   contribution_current[i] = share
  debug_on = self.logger.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self.data_layer.data['NUMBER_OF_EVSE']):
   evse_limit = self.setting.get_evse_current(i + 1)
   if contribution_current[i] > evse_limit:
    if debug_on:
     caps.append('EVSE{}({}->{})'.format(i + 1, contribution_current[i], evse_limit))
    contribution_current[i] = evse_limit
  if active != active_before:
   self.logger.info('SPLIT ACTIVE {} -> {} [{}] total={}A podil={}A connected={} ev_state={} hold={} -> {}'.format(active_before, active, reason, current, share, len(connected), self.data_layer.data['EV_STATE'], self.__restart_hold, contribution_current))
  elif debug_on:
   self.logger.debug('SPLIT active={} [{}] total={}A podil={}A connected={} ev_state={} hold={} cap={} -> {}'.format(active, reason, current, share, len(connected), self.data_layer.data['EV_STATE'], self.__restart_hold, caps, contribution_current))
  return contribution_current
 def check_if_ev_is_connected(self):
  for i in range(0, self.data_layer.data['NUMBER_OF_EVSE']):
   if self.__data_at('EV_STATE', i + 1) == 2:
    return True
  return False
 def check_if_ev_is_charging(self):
  for i in range(0, self.data_layer.data['NUMBER_OF_EVSE']):
   if self.__data_at('EV_STATE', i + 1) in (3, 4):
    return True
  return False
class DataLayer:
 def resize(self, count):
  self.data['NUMBER_OF_EVSE'] = count
  telemetry = self.data['EVSE_TELEMETRY']
  del telemetry[count:]
  while len(telemetry) < count:
   telemetry.append(None)
  for key in ('ACTUAL_CONFIG_CURRENT', 'ACTUAL_OUTPUT_CURRENT', 'EV_STATE', 'EV_COMM_ERR'):
   values = self.data[key]
   del values[count:]
   while len(values) < count:
    values.append(0)
 def received(self, number, values):
  i = number - 1
  self.data['ACTUAL_CONFIG_CURRENT'][i] = values[0]
  self.data['ACTUAL_OUTPUT_CURRENT'][i] = values[1]
  self.data['EV_STATE'][i] = values[2]
  self.data['EV_COMM_ERR'][i] = 0
 def failed(self, number, immediate=False):
  i = number - 1
  self.data['EVSE_TELEMETRY'][i] = None
  errors = min(11, self.data['EV_COMM_ERR'][i] + 1)
  if immediate or errors > 10:
   self.received(number, (0, 0, 0))
  self.data['EV_COMM_ERR'][i] = errors
 def __str__(self):
  return json.dumps(self.data)
 def __init__(self):
  self.data = {}
  self.data['ACTUAL_CONFIG_CURRENT'] = []
  self.data['ACTUAL_OUTPUT_CURRENT'] = []
  self.data['EV_STATE'] = []
  self.data['EV_COMM_ERR'] = []
  self.data['EVSE_TELEMETRY'] = []
  self.data['NUMBER_OF_EVSE'] = 0
