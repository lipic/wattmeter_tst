import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import _ar
collect()
_eK = (0, 0, 0, False, 0, 0, 0, False, 0)
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self._am = evse
  self._bS = _cn()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._fi = wifi
  self._ct = None
  self._ev = _ar()
  self._by = 0
  self._ae = False
  self._aW = 0
  self._z = 0
  self._au = 0
  self._E = 0
  self._y = self.setting.config['chargeMode']
  self._ah = {}
  self._at = 0
  self._ai = 0
  self._bj = False
  self._aM = 0
  self._aN = False
  self._av = False
  self._p = None
  self._aj = None
  self._ep = {}
  self._U = None
  self._K = 'balance'
  self._dK = _eK
  self._dJ = {}
  self._eo = 0
  self._T = None
  self._en = None
  self._eB = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eB.setLevel(ulogging.DEBUG)
  else:
   self._eB.setLevel(ulogging.INFO)
 def stations(self):
  if self._ct is None:
   from main.evse_wifi import _aL
   self._ct = _aL(self._fi, self.setting)
  return self._ct
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self._bS.data.items()}
  data['EVSE_RS485'] = self._ev.snapshot(self.setting.links)
  if self._aj is not None:
   age = time.ticks_diff(time.ticks_ms(), self._aj)
   if self.setting._dA != self._p or not 0 <= age < self._ct._dt:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  errors = data['EV_COMM_ERR']
  data['EVSE_MISSED'] = errors[:]
  if self.setting._dA == self._U:
   for number, seen in self._ep.items():
    i = number - 1
    if i < len(errors) and errors[i] and (seen[0] < 3) and (0 <= time.ticks_diff(time.ticks_ms(), seen[1]) < self._ct._dt):
     errors[i] = 0
     data['ACTUAL_CONFIG_CURRENT'][i] = seen[2]
     data['ACTUAL_OUTPUT_CURRENT'][i] = seen[3]
     data['EV_STATE'][i] = seen[4]
     data['EVSE_TELEMETRY'][i] = seen[5]
  return data
 def _bL(self, wifi, _dA):
  if _dA != self._U:
   self._ep = {}
   self._U = _dA
  data = self._bS.data
  for number in wifi:
   i = number - 1
   if data['EV_COMM_ERR'][i]:
    if number in self._ep:
     seen = self._ep[number]
     self._ep[number] = (min(3, seen[0] + 1),) + seen[1:]
   else:
    self._ep[number] = (0, time.ticks_ms(), data['ACTUAL_CONFIG_CURRENT'][i], data['ACTUAL_OUTPUT_CURRENT'][i], data['EV_STATE'][i], data['EVSE_TELEMETRY'][i])
 async def evse_handler(self):
  self._by = 0
  self._a()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  _dA = self.setting._dA
  status = ['FAILED_READ'] * count
  wifi = {}
  self._bS.resize(count)
  self._ev.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self._bS.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self._L(1000, 3, _id=i + 1)
   except Exception as e:
    pass
   _ee = self._bS.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._ev._dZ(i + 1, _ee)
  _cU = False
  if wifi:
   _ba = time.ticks_ms()
   _dz = await self.stations()._dy(wifi, _dA)
   for number in wifi:
    if _dz.get(number) is None:
     self._bS.failed(number, True)
     _cU = True
    else:
     self._bS.received(number, _dz[number])
     status[number - 1] = 'SUCCESS_READ'
  if _dA != self.setting._dA:
   self._A()
   return 'EVSE config changed'
  modes = self._ct.modes if wifi else {}
  if _cU:
   for number in wifi:
    if number not in modes and number in self._dJ:
     modes[number] = self._dJ[number]
  if modes != self._dJ:
   self._dJ = dict(modes)
   self._A()
  fast = [i for i in range(count) if modes.get(i + 1) == 'fast']
  eco = [i for i in range(count) if modes.get(i + 1, 'eco') == 'eco']
  _M = self.setting.config['sw,ENABLE CHARGING'] == '1'
  _dp = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == 0
  _cy = self.setting.config['sw,ENABLE BALANCING'] == '1'
  _cN = _dp or _cy
  _aX = _M and (_cN or bool(fast))
  hold = self._ct is not None and self._ct.holding()
  _cc = bool(wifi) and (self._av or any((s != 'SUCCESS_READ' for s in status)))
  _dw = self.wattmeter._bT() and (not (_aX and _cc)) and (not hold)
  self._eo = self._eo + 1 if _cc else 0
  _ey = _aX and _cc and (not hold) and (self._eo <= 2) and (self._en is not None) and (self._T == _dA) and self.wattmeter._bT() and (not self._aO())
  if _ey:
   current = 0
  elif _dw:
   if self._aN:
    self._aN = False
   current = self._s(eco)
  else:
   if not self._aN:
    self._aN = True
   self._A()
   current = 0
  _W = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if _W > current:
   _W = current
  _aT = None
  _bY = None
  if _ey:
   pass
  elif _aX and (not _dw):
   _aT = [0] * self._bS.data['NUMBER_OF_EVSE']
  elif _M:
   if fast:
    self._eq()
    _bY = self._c(self._s(fast, True), fast)
    self._eq()
   if _dp:
    if self.wattmeter._bS.data['A'] != 1:
     _W = 0
    _aT = self._c(_W, eco)
   elif _cy:
    _aT = self._c(current, eco)
  _bc = []
  limits = {}
  held = [None] * count
  for i in range(0, self._bS.data['NUMBER_OF_EVSE']):
   if self.setting._dA != _dA:
    self._A()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self._eB.isEnabledFor(ulogging.DEBUG):
      pass
     continue
    mode = modes.get(i + 1)
    if mode == 'manual':
     _aH = 0
     source = 'MANUAL'
    elif _ey:
     _aH, source = self._en[i]
    elif hold or (_M and (_cN or mode == 'fast') and (not _dw)):
     _aH = 0
     source = 'EVSE-HOLD' if hold or _cc else 'METER-ERR'
    elif _M:
     if mode == 'fast':
      _aH = _bY[i]
      source = 'FAST'
     elif _dp:
      _aH = _aT[i]
      source = 'HDO'
     elif _cy:
      _aH = _aT[i]
      source = 'BALANCE'
     else:
      _aH = self.setting._O(i + 1)
      source = 'MANUAL'
    else:
     _aH = 0
     source = 'CHARGING-OFF'
    held[i] = (_aH, source)
    self._bk(i + 1, _aH, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self._K
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'FAST': 'grid', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (_aH, reason)
     continue
    async with self._am as e:
     await e.writeEvseRegister(1000, [_aH], i + 1)
   except Exception as e:
    _bc.append('ID {}: {}'.format(i + 1, e))
  if _dw and (not _ey):
   self._en = held
   self._T = _dA
  self._av = bool(wifi and _bc)
  if limits:
   self._av = True
   _cB = await self.stations()._cV(limits, _dA)
   if self.setting._dA != _dA:
    self._A()
    return 'EVSE config changed'
   for number in limits:
    result = _cB.get(number)
    self._bS.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self._bS.failed(number, True)
     _bc.append('EVSE {} Wi-Fi'.format(number))
   self._p = _dA
   self._aj = _ba
   self._av = bool(_bc)
  if wifi:
   self._bL(wifi, _dA)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._ev.poll(self._am, self.setting, _dA)
   self._by = time.ticks_diff(time.ticks_ms(), start)
  if _cU:
   _bc.append('Wi-Fi EVSE unavailable')
  if _bc:
   raise Exception('evse_handler error: {}'.format('; '.join(_bc)))
  return 'Read: {}'.format(status)
 def _bk(self, _dU, current, source):
  state = self._cp('EV_STATE', _dU)
  cfg = self._cp('ACTUAL_CONFIG_CURRENT', _dU)
  out = self._cp('ACTUAL_OUTPUT_CURRENT', _dU)
  last = self._ah.get(_dU)
  if last != current:
   self._ah[_dU] = current
   if last is not None and (last == 0) != (current == 0):
    pass
   else:
    pass
  elif self._eB.isEnabledFor(ulogging.DEBUG):
   pass
 def _cp(self, key, _dU):
  if len(self._bS.data[key]) >= _dU:
   return self._bS.data[key][_dU - 1]
  return 0
 def _a(self):
  _bp = self.setting.config['chargeMode']
  if _bp != self._y:
   self._y = _bp
   self._A()
 def _aO(self):
  data = self.wattmeter._bS.data
  limit = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  for key in ('I1', 'I2', 'I3'):
   value = data[key]
   if value > 32767:
    value -= 65536
   if int(round(value / 100.0)) > limit:
    return True
  return False
 def _eq(self):
  state = (self._E, self._au, self._z, self._ae, self._aW, self._at, self._ai, self._bj, self._aM)
  self._E, self._au, self._z, self._ae, self._aW, self._at, self._ai, self._bj, self._aM = self._dK
  self._dK = state
 def _A(self):
  self._dK = _eK
  self._en = None
  self._E = 0
  self._au = 0
  self._z = 0
  self._ae = False
  self._aW = 0
  self._at = 0
  self._ai = 0
 async def _L(self, reg, length, _id):
  try:
   async with self._am as e:
    receive_data = await e.readEvseRegister(reg, length, _id)
   if reg == 1000 and isinstance(receive_data, (bytes, bytearray)) and (len(receive_data) == 6):
    self._bS.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self._bS.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self._bS.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def _s(self, numbers=None, _cG=False):
  if numbers is None:
   numbers = range(0, self._bS.data['NUMBER_OF_EVSE'])
  delta = 0
  i1 = self.wattmeter._bS.data['I1']
  if i1 > 32767:
   i1 -= 65536
  i2 = self.wattmeter._bS.data['I2']
  if i2 > 32767:
   i2 -= 65536
  i3 = self.wattmeter._bS.data['I3']
  if i3 > 32767:
   i3 -= 65536
  _bx = int(round(max(i1, i2, i3) / 100.0))
  _bz = i1 + i2 + i3
  _bn = int(round(_bz / 300))
  _bt = int(self.setting.config['in,PV-GRID-ASSIST-A'])
  if _bt == 0:
   _bt = -1
  hdo = False
  if 1 == self.wattmeter._bS.data['A'] and 1 == int(self.setting.config['sw,WHEN AC IN: CHARGING']):
   hdo = True
  if not _cG and self.setting.config['btn,PHOTOVOLTAIC'] == '1' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bt - int(round(i1 / 100.0))
   _cD = 'PV-L1'
  elif not _cG and self.setting.config['btn,PHOTOVOLTAIC'] == '2' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bt - _bn
   _cD = 'PV-AVG'
  else:
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bx
   _cD = 'GRID'
  if _bx > int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']):
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bx
   _cD = 'GRID-OVERLOAD'
  if not _cG:
   self._K = 'solar' if _cD.startswith('PV-') else 'grid'
  _cj = self._E
  branch = 'IDLE'
  self._au = self._au + 1
  _dR = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if _dR * 0.5 + delta < 0:
   self._E = 0
   if self._z == 0:
    pass
   branch = 'PANIC-STOP'
   self._z = 1
  if delta < 0 and self._au % 2 == 0:
   if '0' == self.setting.config['btn,PHOTOVOLTAIC']:
    self._ae = True
    self._aW = 1
    self._E = self._E + delta
    branch = 'DOWN-STEP(delta)'
   else:
    self._E = self._E - 1
    branch = 'DOWN-1'
    if self._E < 6:
     self._ae = True
     self._aW = 1
     branch = 'DOWN-1+LOCK(req<6)'
   self._au = 0
  elif self._z > 0:
   self._E = 0
   self._au = 0
   branch = 'DELAY-HOLD-0'
  elif not self._ae and self._au % 3 == 0 and (delta >= (1 if _cD.startswith('GRID') else 0)):
   if delta >= 6 and self._f(numbers):
    self._E = self._E + 1
    branch = 'UP-connected'
   elif self._h(numbers):
    self._E = self._E + 1
    branch = 'UP-charging'
   else:
    branch = 'UP-BLOCKED'
   self._au = 0
  if self._au >= 3:
   self._au = 0
  if self._aW >= 30:
   self._aW = 0
   self._ae = False
  if self._ae == True or self._aW > 0:
   self._aW = self._aW + 1
  if self._z > 0:
   self._z = self._z + 1
  if self.setting.config['btn,PHOTOVOLTAIC'] == '0':
   if self._z > 60:
    self._z = 0
  elif self._z > 10:
   self._z = 0
  _bC = 0
  for i in numbers:
   _bC += self.setting._O(i + 1)
  if self._E > _bC:
   branch = branch + '+CAP'
   self._E = _bC
  if self._E < 0:
   self._E = 0
  if self._ae != self._bj:
   self._bj = self._ae
  if (self._z > 0) != (self._aM > 0):
   pass
  self._aM = self._z
  if _cj != self._E:
   pass
  elif self._eB.isEnabledFor(ulogging.DEBUG):
   pass
  return self._E
 def _q(self, current, connected):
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
   numbers = range(0, self._bS.data['NUMBER_OF_EVSE'])
  connected = []
  for i in numbers:
   if self._cp('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  _ax = self._at
  active, reason = self._q(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  _t = [0] * self._bS.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   _t[i] = share
  _dn = self._eB.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self._bS.data['NUMBER_OF_EVSE']):
   _bX = self.setting._O(i + 1)
   if _t[i] > _bX:
    if _dn:
     caps.append('EVSE{}({}->{})'.format(i + 1, _t[i], _bX))
    _t[i] = _bX
  if active != _ax:
   pass
  elif _dn:
   pass
  return _t
 def _f(self, numbers=None):
  for i in range(0, self._bS.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._cp('EV_STATE', i + 1) == 2:
    return True
  return False
 def _h(self, numbers=None):
  for i in range(0, self._bS.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._cp('EV_STATE', i + 1) in (3, 4):
    return True
  return False
class _cn:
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
 def failed(self, number, _cH=False):
  i = number - 1
  self.data['EVSE_TELEMETRY'][i] = None
  errors = min(11, self.data['EV_COMM_ERR'][i] + 1)
  if _cH or errors > 10:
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
