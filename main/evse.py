import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import _ar
collect()
_fe = (0, 0, 0, False, 0, 0, 0, False, 0)
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self._am = evse
  self._bU = _cp()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._fD = wifi
  self._cx = None
  self.mark = None
  self._eM = _ar()
  self._bA = 0
  self._ad = False
  self._aX = 0
  self._y = 0
  self._au = 0
  self._E = 0
  self._x = self.setting.config['chargeMode']
  self._ah = {}
  self._at = 0
  self._ai = 0
  self._bl = False
  self._aM = 0
  self._aN = True
  self._av = False
  self._k = None
  self._aj = None
  self._eF = {}
  self._T = None
  self._J = 'balance'
  self._dU = _fe
  self._dT = {}
  self._eE = 0
  self._S = None
  self._ct = 0
  self._dS = (0, '')
  self._eC = {}
  self._df = None
  self._eD = None
  self._eT = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eT.setLevel(ulogging.DEBUG)
  else:
   self._eT.setLevel(ulogging.INFO)
 def stations(self):
  if self._cx is None:
   from main.evse_wifi import _aL
   self._cx = _aL(self._fD, self.setting)
   if self.mark is not None:
    self._cx.mark = self.mark
  return self._cx
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self._bU.data.items()}
  data['EVSE_RS485'] = self._eM.snapshot(self.setting.links)
  if self._aj is not None:
   age = time.ticks_diff(time.ticks_ms(), self._aj)
   if self.setting._dH != self._k or not 0 <= age < self._cx._dz:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  errors = data['EV_COMM_ERR']
  data['EVSE_MISSED'] = errors[:]
  if self.setting._dH == self._T:
   for number, seen in self._eF.items():
    i = number - 1
    if i < len(errors) and errors[i] and (seen[0] < 3) and (0 <= time.ticks_diff(time.ticks_ms(), seen[1]) < self._cx._dz):
     errors[i] = 0
     data['ACTUAL_CONFIG_CURRENT'][i] = seen[2]
     data['ACTUAL_OUTPUT_CURRENT'][i] = seen[3]
     data['EV_STATE'][i] = seen[4]
     data['EVSE_TELEMETRY'][i] = seen[5]
  return data
 def _bN(self, wifi, _dH):
  if _dH != self._T:
   self._eF = {}
   self._T = _dH
  data = self._bU.data
  for number in wifi:
   i = number - 1
   if data['EV_COMM_ERR'][i]:
    if number in self._eF:
     seen = self._eF[number]
     self._eF[number] = (min(3, seen[0] + 1),) + seen[1:]
   else:
    self._eF[number] = (0, time.ticks_ms(), data['ACTUAL_CONFIG_CURRENT'][i], data['ACTUAL_OUTPUT_CURRENT'][i], data['EV_STATE'][i], data['EVSE_TELEMETRY'][i])
 async def evse_handler(self):
  self._bA = 0
  self._a()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  _dH = self.setting._dH
  status = ['FAILED_READ'] * count
  wifi = {}
  self._bU.resize(count)
  self._eM.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self._bU.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self._K(1000, 3, _id=i + 1)
   except Exception as e:
    pass
   _et = self._bU.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._eM._en(i + 1, _et)
  _cW = False
  if wifi:
   _bb = time.ticks_ms()
   _dG = await self.stations()._dF(wifi, _dH)
   for number in wifi:
    if _dG.get(number) is None:
     self._bU.failed(number, True)
     _cW = True
    else:
     self._bU.received(number, _dG[number])
     status[number - 1] = 'SUCCESS_READ'
  if _dH != self.setting._dH:
   self._z()
   return 'EVSE config changed'
  modes = self._cx.modes if wifi else {}
  if _cW:
   for number in wifi:
    if number not in modes and number in self._dT:
     modes[number] = self._dT[number]
  if modes != self._dT:
   self._dT = dict(modes)
   self._z()
  fast = [i for i in range(count) if modes.get(i + 1) == 'fast']
  eco = [i for i in range(count) if modes.get(i + 1, 'eco') == 'eco']
  _L = self.setting.config['sw,ENABLE CHARGING'] == '1'
  _dv = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == 0
  _cB = self.setting.config['sw,ENABLE BALANCING'] == '1'
  _cP = _dv or _cB
  _aY = _L and (_cP or bool(fast))
  hold = self._cx is not None and self._cx.holding()
  _ce = bool(wifi) and (self._av or any((s != 'SUCCESS_READ' for s in status)))
  if _ce and count == 1 and (status[0] == 'SUCCESS_READ') and (not hold) and (self._eE >= 2) and self._D():
   _ce = False
  _dD = self.wattmeter._bV() and (not (_aY and _ce)) and (not hold)
  self._eE = self._eE + 1 if _ce else 0
  _eP = _aY and _ce and (not hold) and (self._eE <= 2) and (self._eD is not None) and (self._S == _dH) and self.wattmeter._bV() and (not self._aO())
  if _eP:
   current = 0
  elif _dD:
   if self._aN:
    self._aN = False
    _eq = self._u(eco, fast)
   current = self._p(eco)
   self._eC = {'BALANCE': self._bk(eco)}
  else:
   if not self._aN:
    self._aN = True
   if hold or not _ce or (not self._D()):
    self._z()
   self._eC = {}
   current = 0
  _V = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if _V > current:
   _V = current
  _aU = None
  _ca = None
  if _eP:
   pass
  elif _aY and (not _dD):
   _aU = [0] * self._bU.data['NUMBER_OF_EVSE']
  elif _L:
   if fast:
    self._eG()
    _ca = self._c(self._p(fast, True), fast)
    self._eC['FAST'] = self._bk(fast)
    self._eG()
   if _dv:
    if self.wattmeter._bU.data['A'] != 1:
     _V = 0
    _aU = self._c(_V, eco)
   elif _cB:
    _aU = self._c(current, eco)
  _bd = []
  limits = {}
  held = [None] * count
  for i in range(0, self._bU.data['NUMBER_OF_EVSE']):
   if self.setting._dH != _dH:
    self._z()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self._eT.isEnabledFor(ulogging.DEBUG):
      pass
     continue
    mode = modes.get(i + 1)
    if mode == 'manual':
     _aH = 0
     source = 'MANUAL'
    elif _eP:
     _aH, source = self._eD[i]
    elif hold or (_L and (_cP or mode == 'fast') and (not _dD)):
     _aH = 0
     source = 'EVSE-HOLD' if hold or _ce else 'METER-ERR'
    elif _L:
     if mode == 'fast':
      _aH = _ca[i]
      source = 'FAST'
     elif _dv:
      _aH = _aU[i]
      source = 'HDO'
     elif _cB:
      _aH = _aU[i]
      source = 'BALANCE'
     else:
      _aH = self.setting._N(i + 1)
      source = 'MANUAL'
    else:
     _aH = 0
     source = 'CHARGING-OFF'
    held[i] = (_aH, source)
    self._bm(i + 1, _aH, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self._J
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'FAST': 'grid', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (_aH, reason, self._eC.get(source))
     continue
    async with self._am as e:
     await e.writeEvseRegister(1000, [_aH], i + 1)
   except Exception as e:
    _bd.append('ID {}: {}'.format(i + 1, e))
  if _dD and (not _eP):
   self._eD = held
   self._S = _dH
   self._ct = time.ticks_ms()
  self._av = bool(wifi and _bd)
  if limits:
   self._av = True
   _cE = await self.stations()._cX(limits, _dH)
   if self.setting._dH != _dH:
    self._z()
    return 'EVSE config changed'
   for number in limits:
    result = _cE.get(number)
    self._bU.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self._bU.failed(number, True)
     _bd.append('EVSE {} Wi-Fi'.format(number))
   self._k = _dH
   self._aj = _bb
   self._av = bool(_bd)
  if wifi:
   self._bN(wifi, _dH)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._eM.poll(self._am, self.setting, _dH)
   self._bA = time.ticks_diff(time.ticks_ms(), start)
  if _cW:
   _bd.append('Wi-Fi EVSE unavailable')
  if _bd:
   raise Exception('evse_handler error: {}'.format('; '.join(_bd)))
  return 'Read: {}'.format(status)
 def _bm(self, _ei, current, source):
  state = self._cr('EV_STATE', _ei)
  cfg = self._cr('ACTUAL_CONFIG_CURRENT', _ei)
  out = self._cr('ACTUAL_OUTPUT_CURRENT', _ei)
  last = self._ah.get(_ei)
  if last != current:
   self._ah[_ei] = current
   if last is not None and (last == 0) != (current == 0):
    pass
   else:
    pass
  elif self._eT.isEnabledFor(ulogging.DEBUG):
   pass
 def _cr(self, key, _ei):
  if len(self._bU.data[key]) >= _ei:
   return self._bU.data[key][_ei - 1]
  return 0
 def _a(self):
  _br = self.setting.config['chargeMode']
  if _br != self._x:
   self._x = _br
   self._z()
 def _aO(self):
  data = self.wattmeter._bU.data
  limit = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  for key in ('I1', 'I2', 'I3'):
   value = data[key]
   if value > 32767:
    value -= 65536
   if int(round(value / 100.0)) > limit:
    return True
  return False
 def _bk(self, numbers):
  free, source = self._dS
  data = self._bU.data
  for i in numbers:
   if self._cr('EV_STATE', i + 1) not in (3, 4):
    continue
   telemetry = data['EVSE_TELEMETRY'][i] or {}
   amps = telemetry.get('currents_ca')
   if amps is None:
    one = data['ACTUAL_CONFIG_CURRENT'][i] * 100
    amps = (one, 0, 0) if telemetry.get('phases') == 1 else (one, one, one)
   if source == 'PV-AVG':
    free += sum(amps) / 300
   else:
    free += (amps[0] if source == 'PV-L1' else max(amps)) / 100
  return max(0, min(80, int(free)))
 def _eG(self):
  state = (self._E, self._au, self._y, self._ad, self._aX, self._at, self._ai, self._bl, self._aM)
  self._E, self._au, self._y, self._ad, self._aX, self._at, self._ai, self._bl, self._aM = self._dU
  self._dU = state
 def _D(self):
  if not self.wattmeter._bV() or self._aO():
   return False
  kept = self._df
  if kept is None:
   if self._eD is None:
    return False
   spare = self._dU
   self._eG()
   kept = (self._dU, spare, self._ct)
  self._z()
  self._df = kept
  self._aN = True
  return True
 def _ag(self, numbers):
  data = self._bU.data
  amps = [data['ACTUAL_CONFIG_CURRENT'][i] for i in numbers if i + 1 in self.setting.links and self._cr('EV_STATE', i + 1) in (3, 4)]
  return (sum(amps), 0, 0, False, 0, len(amps), 0, False, 0)
 def _u(self, eco, fast):
  kept, self._df = (self._df, None)
  if kept is None or not 0 <= time.ticks_diff(time.ticks_ms(), kept[2]) < 60000:
   kept = (self._ag(eco), self._ag(fast))
   if not kept[0][0] and (not kept[1][0]):
    return 0
  free = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  data = self.wattmeter._bU.data
  free -= max((int(round((v - 65536 if v > 32767 else v) / 100.0)) for v in (data['I1'], data['I2'], data['I3'])))
  for i, state in enumerate(self._bU.data['EV_STATE']):
   if state in (3, 4):
    free += self._bU.data['ACTUAL_CONFIG_CURRENT'][i]
  ready = max(0, min(kept[1][0], free))
  request = max(0, min(kept[0][0], free - ready))
  self._dU = (request,) + kept[0][1:]
  self._eG()
  self._dU = (ready,) + kept[1][1:]
  return request + ready
 def _z(self):
  self._df = None
  self._dU = _fe
  self._eD = None
  self._E = 0
  self._au = 0
  self._y = 0
  self._ad = False
  self._aX = 0
  self._at = 0
  self._ai = 0
 async def _K(self, reg, length, _id):
  try:
   async with self._am as e:
    receive_data = await e.readEvseRegister(reg, length, _id)
   if reg == 1000 and isinstance(receive_data, (bytes, bytearray)) and (len(receive_data) == 6):
    self._bU.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self._bU.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self._bU.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def _p(self, numbers=None, _cJ=False):
  if numbers is None:
   numbers = range(0, self._bU.data['NUMBER_OF_EVSE'])
  delta = 0
  i1 = self.wattmeter._bU.data['I1']
  if i1 > 32767:
   i1 -= 65536
  i2 = self.wattmeter._bU.data['I2']
  if i2 > 32767:
   i2 -= 65536
  i3 = self.wattmeter._bU.data['I3']
  if i3 > 32767:
   i3 -= 65536
  _bz = int(round(max(i1, i2, i3) / 100.0))
  _bB = i1 + i2 + i3
  _bp = int(round(_bB / 300))
  _bv = int(self.setting.config['in,PV-GRID-ASSIST-A'])
  if _bv == 0:
   _bv = -1
  hdo = False
  if 1 == self.wattmeter._bU.data['A'] and 1 == int(self.setting.config['sw,WHEN AC IN: CHARGING']):
   hdo = True
  if not _cJ and self.setting.config['btn,PHOTOVOLTAIC'] == '1' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bv - int(round(i1 / 100.0))
   _cG = 'PV-L1'
  elif not _cJ and self.setting.config['btn,PHOTOVOLTAIC'] == '2' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bv - _bp
   _cG = 'PV-AVG'
  else:
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bz
   _cG = 'GRID'
  if _bz > int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']):
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bz
   _cG = 'GRID-OVERLOAD'
  self._dS = (delta, _cG)
  if not _cJ:
   self._J = 'solar' if _cG.startswith('PV-') else 'grid'
  _cl = self._E
  branch = 'IDLE'
  self._au = self._au + 1
  _ef = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if _ef * 0.5 + delta < 0:
   self._E = 0
   if self._y == 0:
    pass
   branch = 'PANIC-STOP'
   self._y = 1
  if delta < 0 and self._au % 2 == 0:
   if '0' == self.setting.config['btn,PHOTOVOLTAIC']:
    self._ad = True
    self._aX = 1
    self._E = self._E + delta
    branch = 'DOWN-STEP(delta)'
   else:
    self._E = self._E - 1
    branch = 'DOWN-1'
    if self._E < 6:
     self._ad = True
     self._aX = 1
     branch = 'DOWN-1+LOCK(req<6)'
   self._au = 0
  elif self._y > 0:
   self._E = 0
   self._au = 0
   branch = 'DELAY-HOLD-0'
  elif not self._ad and self._au % 3 == 0 and (delta >= (1 if _cG.startswith('GRID') else 0)):
   if delta >= 6 and self._e(numbers):
    self._E = self._E + 1
    branch = 'UP-connected'
   elif self._f(numbers):
    self._E = self._E + 1
    branch = 'UP-charging'
   else:
    branch = 'UP-BLOCKED'
   self._au = 0
  if _cG == 'GRID' and delta >= 6 > self._E and (not self._ad) and (self._y == 0) and (not self._dU[0]) and self._e(numbers):
   self._E = 6
   branch = 'UP-START'
  if self._au >= 3:
   self._au = 0
  if self._aX >= 30:
   self._aX = 0
   self._ad = False
  if self._ad == True or self._aX > 0:
   self._aX = self._aX + 1
  if self._y > 0:
   self._y = self._y + 1
  if self.setting.config['btn,PHOTOVOLTAIC'] == '0':
   if self._y > 60:
    self._y = 0
  elif self._y > 10:
   self._y = 0
  _bE = 0
  for i in numbers:
   _bE += self.setting._N(i + 1)
  if self._E > _bE:
   branch = branch + '+CAP'
   self._E = _bE
  if self._E < 0:
   self._E = 0
  if self._ad != self._bl:
   self._bl = self._ad
  if (self._y > 0) != (self._aM > 0):
   pass
  self._aM = self._y
  if _cl != self._E:
   pass
  elif self._eT.isEnabledFor(ulogging.DEBUG):
   pass
  return self._E
 def _o(self, current, connected):
  if self._ai > 0:
   self._ai -= 1
  active = self._at
  reason = 'KEEP'
  if active > connected:
   active = connected
   reason = 'CLAMP-connected({})'.format(connected)
  possible = int(current // 6)
  if possible > connected:
   possible = connected
  if possible < active:
   if active > 1:
    self._ai = 20
   active = possible
   reason = 'DOWN'
  elif possible > active:
   if active == 0:
    active = 1
    reason = 'UP-FIRST'
   else:
    need = 6 * (active + 1) + 2
    if self._ai > 0:
     reason = 'UP-BLOCKED-HOLD'
    elif current < need:
     reason = 'UP-BLOCKED-MARGIN'
    else:
     active += 1
     reason = 'UP'
  self._at = active
  return (active, reason)
 def _c(self, current, numbers=None):
  if numbers is None:
   numbers = range(0, self._bU.data['NUMBER_OF_EVSE'])
  connected = []
  for i in numbers:
   if self._cr('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  _ax = self._at
  active, reason = self._o(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  _q = [0] * self._bU.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   _q[i] = share
  _dt = self._eT.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self._bU.data['NUMBER_OF_EVSE']):
   _bZ = self.setting._N(i + 1)
   if _q[i] > _bZ:
    if _dt:
     caps.append('EVSE{}({}->{})'.format(i + 1, _q[i], _bZ))
    _q[i] = _bZ
  if active != _ax:
   pass
  elif _dt:
   pass
  return _q
 def _e(self, numbers=None):
  for i in range(0, self._bU.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._cr('EV_STATE', i + 1) == 2:
    return True
  return False
 def _f(self, numbers=None):
  for i in range(0, self._bU.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._cr('EV_STATE', i + 1) in (3, 4):
    return True
  return False
class _cp:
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
 def failed(self, number, _cK=False):
  i = number - 1
  self.data['EVSE_TELEMETRY'][i] = None
  errors = min(11, self.data['EV_COMM_ERR'][i] + 1)
  if _cK or errors > 10:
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
