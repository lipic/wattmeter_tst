import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import _ap
collect()
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self._ak = evse
  self._bM = _cg()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._eN = wifi
  self._cl = None
  self._ee = _ap()
  self._bu = 0
  self._ac = False
  self._aT = 0
  self._z = 0
  self._as = 0
  self._E = 0
  self._y = self.setting.config['chargeMode']
  self._af = {}
  self._ar = 0
  self._ag = 0
  self._bg = False
  self._aK = 0
  self._aL = False
  self._at = False
  self._p = None
  self._ah = None
  self._K = 'balance'
  self._ej = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._ej.setLevel(ulogging.DEBUG)
  else:
   self._ej.setLevel(ulogging.INFO)
 def stations(self):
  if self._cl is None:
   from main.evse_wifi import _aJ
   self._cl = _aJ(self._eN, self.setting)
  return self._cl
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self._bM.data.items()}
  data['EVSE_RS485'] = self._ee.snapshot(self.setting.links)
  if self._ah is not None:
   age = time.ticks_diff(time.ticks_ms(), self._ah)
   if self.setting._dr != self._p or not 0 <= age < self._cl._dk:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  return data
 async def evse_handler(self):
  self._bu = 0
  self._a()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  _dr = self.setting._dr
  status = ['FAILED_READ'] * count
  wifi = {}
  self._bM.resize(count)
  self._ee.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self._bM.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self._L(1000, 3, _id=i + 1)
   except Exception as e:
    pass
   _dR = self._bM.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._ee._dM(i + 1, _dR)
  _cL = False
  if wifi:
   _aX = time.ticks_ms()
   _dq = await self.stations()._dp(wifi, _dr)
   for number in wifi:
    if _dq.get(number) is None:
     self._bM.failed(number, True)
     _cL = True
    else:
     self._bM.received(number, _dq[number])
     status[number - 1] = 'SUCCESS_READ'
  if _dr != self.setting._dr:
   self._A()
   return 'EVSE config changed'
  _M = self.setting.config['sw,ENABLE CHARGING'] == '1'
  _dg = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == 0
  _cq = self.setting.config['sw,ENABLE BALANCING'] == '1'
  _aU = _M and (_dg or _cq)
  hold = self._cl is not None and self._cl.holding()
  _bV = bool(wifi) and (self._at or any((s != 'SUCCESS_READ' for s in status)))
  _dn = self.wattmeter._bN() and (not (_aU and _bV)) and (not hold)
  if _dn:
   if self._aL:
    self._aL = False
   current = self._s()
  else:
   if not self._aL:
    self._aL = True
   self._A()
   current = 0
  _U = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if _U > current:
   _U = current
  _aQ = None
  if _aU and (not _dn):
   _aQ = [0] * self._bM.data['NUMBER_OF_EVSE']
  elif _M:
   if _dg:
    if self.wattmeter._bM.data['A'] != 1:
     _U = 0
    _aQ = self._c(_U)
   elif _cq:
    _aQ = self._c(current)
  _aZ = []
  limits = {}
  for i in range(0, self._bM.data['NUMBER_OF_EVSE']):
   if self.setting._dr != _dr:
    self._A()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self._ej.isEnabledFor(ulogging.DEBUG):
      pass
     continue
    if hold or (_aU and (not _dn)):
     _aF = 0
     source = 'EVSE-HOLD' if hold or _bV else 'METER-ERR'
    elif _M:
     if _dg:
      _aF = _aQ[i]
      source = 'HDO'
     elif _cq:
      _aF = _aQ[i]
      source = 'BALANCE'
     else:
      _aF = self.setting._O(i + 1)
      source = 'MANUAL'
    else:
     _aF = 0
     source = 'CHARGING-OFF'
    self._bh(i + 1, _aF, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self._K
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (_aF, reason)
     continue
    async with self._ak as e:
     await e.writeEvseRegister(1000, [_aF], i + 1)
   except Exception as e:
    _aZ.append('ID {}: {}'.format(i + 1, e))
  self._at = bool(wifi and _aZ)
  if limits:
   self._at = True
   _cu = await self.stations()._cM(limits, _dr)
   if self.setting._dr != _dr:
    self._A()
    return 'EVSE config changed'
   for number in limits:
    result = _cu.get(number)
    self._bM.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self._bM.failed(number, True)
     _aZ.append('EVSE {} Wi-Fi'.format(number))
   self._p = _dr
   self._ah = _aX
   self._at = bool(_aZ)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._ee.poll(self._ak, self.setting, _dr)
   self._bu = time.ticks_diff(time.ticks_ms(), start)
  if _cL:
   _aZ.append('Wi-Fi EVSE unavailable')
  if _aZ:
   raise Exception('evse_handler error: {}'.format('; '.join(_aZ)))
  return 'Read: {}'.format(status)
 def _bh(self, _dH, current, source):
  state = self._ci('EV_STATE', _dH)
  cfg = self._ci('ACTUAL_CONFIG_CURRENT', _dH)
  out = self._ci('ACTUAL_OUTPUT_CURRENT', _dH)
  last = self._af.get(_dH)
  if last != current:
   self._af[_dH] = current
   if last is not None and (last == 0) != (current == 0):
    pass
   else:
    pass
  elif self._ej.isEnabledFor(ulogging.DEBUG):
   pass
 def _ci(self, key, _dH):
  if len(self._bM.data[key]) >= _dH:
   return self._bM.data[key][_dH - 1]
  return 0
 def _a(self):
  _bm = self.setting.config['chargeMode']
  if _bm != self._y:
   self._y = _bm
   self._A()
 def _A(self):
  self._E = 0
  self._as = 0
  self._z = 0
  self._ac = False
  self._aT = 0
  self._ar = 0
  self._ag = 0
 async def _L(self, reg, length, _id):
  try:
   async with self._ak as e:
    receive_data = await e.readEvseRegister(reg, length, _id)
   if reg == 1000 and isinstance(receive_data, (bytes, bytearray)) and (len(receive_data) == 6):
    self._bM.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self._bM.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self._bM.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def _s(self):
  delta = 0
  i1 = self.wattmeter._bM.data['I1']
  if i1 > 32767:
   i1 -= 65536
  i2 = self.wattmeter._bM.data['I2']
  if i2 > 32767:
   i2 -= 65536
  i3 = self.wattmeter._bM.data['I3']
  if i3 > 32767:
   i3 -= 65536
  _bt = int(round(max(i1, i2, i3) / 100.0))
  _bv = i1 + i2 + i3
  _bk = int(round(_bv / 300))
  _bq = int(self.setting.config['in,PV-GRID-ASSIST-A'])
  if _bq == 0:
   _bq = -1
  hdo = False
  if 1 == self.wattmeter._bM.data['A'] and 1 == int(self.setting.config['sw,WHEN AC IN: CHARGING']):
   hdo = True
  if self.setting.config['btn,PHOTOVOLTAIC'] == '1' and hdo == False and (int(self.setting.config['chargeMode']) == 0):
   delta = _bq - int(round(i1 / 100.0))
   _cw = 'PV-L1'
  elif self.setting.config['btn,PHOTOVOLTAIC'] == '2' and hdo == False and (int(self.setting.config['chargeMode']) == 0):
   delta = _bq - _bk
   _cw = 'PV-AVG'
  else:
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bt
   _cw = 'GRID'
  if _bt > int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']):
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bt
   _cw = 'GRID-OVERLOAD'
  self._K = 'solar' if _cw.startswith('PV-') else 'grid'
  _cc = self._E
  branch = 'IDLE'
  self._as = self._as + 1
  _dE = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if _dE * 0.5 + delta < 0:
   self._E = 0
   if self._z == 0:
    pass
   branch = 'PANIC-STOP'
   self._z = 1
  if delta < 0 and self._as % 2 == 0:
   if '0' == self.setting.config['btn,PHOTOVOLTAIC']:
    self._ac = True
    self._aT = 1
    self._E = self._E + delta
    branch = 'DOWN-STEP(delta)'
   else:
    self._E = self._E - 1
    branch = 'DOWN-1'
    if self._E < 6:
     self._ac = True
     self._aT = 1
     branch = 'DOWN-1+LOCK(req<6)'
   self._as = 0
  elif self._z > 0:
   self._E = 0
   self._as = 0
   branch = 'DELAY-HOLD-0'
  elif not self._ac and self._as % 3 == 0 and (delta >= (1 if _cw.startswith('GRID') else 0)):
   if delta >= 6 and self._f():
    self._E = self._E + 1
    branch = 'UP-connected'
   elif self._h():
    self._E = self._E + 1
    branch = 'UP-charging'
   else:
    branch = 'UP-BLOCKED'
   self._as = 0
  if self._as >= 3:
   self._as = 0
  if self._aT >= 30:
   self._aT = 0
   self._ac = False
  if self._ac == True or self._aT > 0:
   self._aT = self._aT + 1
  if self._z > 0:
   self._z = self._z + 1
  if self.setting.config['btn,PHOTOVOLTAIC'] == '0':
   if self._z > 60:
    self._z = 0
  elif self._z > 10:
   self._z = 0
  _bz = 0
  for i in range(0, self._bM.data['NUMBER_OF_EVSE']):
   _bz += self.setting._O(i + 1)
  if self._E > _bz:
   branch = branch + '+CAP'
   self._E = _bz
  if self._E < 0:
   self._E = 0
  if self._ac != self._bg:
   self._bg = self._ac
  if (self._z > 0) != (self._aK > 0):
   pass
  self._aK = self._z
  if _cc != self._E:
   pass
  elif self._ej.isEnabledFor(ulogging.DEBUG):
   pass
  return self._E
 def _q(self, current, connected):
  if self._ag > 0:
   self._ag -= 1
  active = self._ar
  reason = 'KEEP'
  if active > connected:
   active = connected
   reason = 'CLAMP-connected({})'.format(connected)
  possible = int(current // 6)
  if possible > connected:
   possible = connected
  if possible < active:
   if active > 1:
    self._ag = 20
   active = possible
   reason = 'DOWN'
  elif possible > active:
   if active == 0:
    active = 1
    reason = 'UP-FIRST'
   else:
    need = 6 * (active + 1) + 2
    if self._ag > 0:
     reason = 'UP-BLOCKED-HOLD'
    elif current < need:
     reason = 'UP-BLOCKED-MARGIN'
    else:
     active += 1
     reason = 'UP'
  self._ar = active
  return (active, reason)
 def _c(self, current):
  connected = []
  for i in range(0, self._bM.data['NUMBER_OF_EVSE']):
   if self._ci('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  _av = self._ar
  active, reason = self._q(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  _t = [0] * self._bM.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   _t[i] = share
  _de = self._ej.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self._bM.data['NUMBER_OF_EVSE']):
   _bR = self.setting._O(i + 1)
   if _t[i] > _bR:
    if _de:
     caps.append('EVSE{}({}->{})'.format(i + 1, _t[i], _bR))
    _t[i] = _bR
  if active != _av:
   pass
  elif _de:
   pass
  return _t
 def _f(self):
  for i in range(0, self._bM.data['NUMBER_OF_EVSE']):
   if self._ci('EV_STATE', i + 1) == 2:
    return True
  return False
 def _h(self):
  for i in range(0, self._bM.data['NUMBER_OF_EVSE']):
   if self._ci('EV_STATE', i + 1) in (3, 4):
    return True
  return False
class _cg:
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
 def failed(self, number, _cz=False):
  i = number - 1
  self.data['EVSE_TELEMETRY'][i] = None
  errors = min(11, self.data['EV_COMM_ERR'][i] + 1)
  if _cz or errors > 10:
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
