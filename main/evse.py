import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import _at
collect()
_eQ = (0, 0, 0, False, 0, 0, 0, False, 0)
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self._ao = evse
  self._bU = _cp()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._fo = wifi
  self._cw = None
  self._eB = _at()
  self._bA = 0
  self._ag = False
  self._aY = 0
  self._A = 0
  self._aw = 0
  self._G = 0
  self._z = self.setting.config['chargeMode']
  self._aj = {}
  self._av = 0
  self._ak = 0
  self._bl = False
  self._aO = 0
  self._aP = False
  self._ax = False
  self._p = None
  self._al = None
  self._ev = {}
  self._W = None
  self._M = 'balance'
  self._dP = _eQ
  self._dO = {}
  self._eu = 0
  self._V = None
  self._ct = 0
  self._dg = None
  self._et = None
  self._eH = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eH.setLevel(ulogging.DEBUG)
  else:
   self._eH.setLevel(ulogging.INFO)
 def stations(self):
  if self._cw is None:
   from main.evse_wifi import _aN
   self._cw = _aN(self._fo, self.setting)
  return self._cw
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self._bU.data.items()}
  data['EVSE_RS485'] = self._eB.snapshot(self.setting.links)
  if self._al is not None:
   age = time.ticks_diff(time.ticks_ms(), self._al)
   if self.setting._dF != self._p or not 0 <= age < self._cw._dy:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  errors = data['EV_COMM_ERR']
  data['EVSE_MISSED'] = errors[:]
  if self.setting._dF == self._W:
   for number, seen in self._ev.items():
    i = number - 1
    if i < len(errors) and errors[i] and (seen[0] < 3) and (0 <= time.ticks_diff(time.ticks_ms(), seen[1]) < self._cw._dy):
     errors[i] = 0
     data['ACTUAL_CONFIG_CURRENT'][i] = seen[2]
     data['ACTUAL_OUTPUT_CURRENT'][i] = seen[3]
     data['EV_STATE'][i] = seen[4]
     data['EVSE_TELEMETRY'][i] = seen[5]
  return data
 def _bN(self, wifi, _dF):
  if _dF != self._W:
   self._ev = {}
   self._W = _dF
  data = self._bU.data
  for number in wifi:
   i = number - 1
   if data['EV_COMM_ERR'][i]:
    if number in self._ev:
     seen = self._ev[number]
     self._ev[number] = (min(3, seen[0] + 1),) + seen[1:]
   else:
    self._ev[number] = (0, time.ticks_ms(), data['ACTUAL_CONFIG_CURRENT'][i], data['ACTUAL_OUTPUT_CURRENT'][i], data['EV_STATE'][i], data['EVSE_TELEMETRY'][i])
 async def evse_handler(self):
  self._bA = 0
  self._a()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  _dF = self.setting._dF
  status = ['FAILED_READ'] * count
  wifi = {}
  self._bU.resize(count)
  self._eB.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self._bU.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self._N(1000, 3, _id=i + 1)
   except Exception as e:
    pass
   _ek = self._bU.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._eB._ee(i + 1, _ek)
  _cX = False
  if wifi:
   _bc = time.ticks_ms()
   _dE = await self.stations()._dD(wifi, _dF)
   for number in wifi:
    if _dE.get(number) is None:
     self._bU.failed(number, True)
     _cX = True
    else:
     self._bU.received(number, _dE[number])
     status[number - 1] = 'SUCCESS_READ'
  if _dF != self.setting._dF:
   self._B()
   return 'EVSE config changed'
  modes = self._cw.modes if wifi else {}
  if _cX:
   for number in wifi:
    if number not in modes and number in self._dO:
     modes[number] = self._dO[number]
  if modes != self._dO:
   self._dO = dict(modes)
   self._B()
  fast = [i for i in range(count) if modes.get(i + 1) == 'fast']
  eco = [i for i in range(count) if modes.get(i + 1, 'eco') == 'eco']
  _O = self.setting.config['sw,ENABLE CHARGING'] == '1'
  _du = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == 0
  _cB = self.setting.config['sw,ENABLE BALANCING'] == '1'
  _cQ = _du or _cB
  _aZ = _O and (_cQ or bool(fast))
  hold = self._cw is not None and self._cw.holding()
  _ce = bool(wifi) and (self._ax or any((s != 'SUCCESS_READ' for s in status)))
  if _ce and count == 1 and (status[0] == 'SUCCESS_READ') and (not hold) and (self._eu >= 2) and self._F():
   _ce = False
  _dB = self.wattmeter._bV() and (not (_aZ and _ce)) and (not hold)
  self._eu = self._eu + 1 if _ce else 0
  _eE = _aZ and _ce and (not hold) and (self._eu <= 2) and (self._et is not None) and (self._V == _dF) and self.wattmeter._bV() and (not self._aQ())
  if _eE:
   current = 0
  elif _dB:
   if self._aP:
    self._aP = False
    _eh = self._x()
   current = self._s(eco)
  else:
   if not self._aP:
    self._aP = True
   if hold or not _ce or (not self._F()):
    self._B()
   current = 0
  _Y = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if _Y > current:
   _Y = current
  _aV = None
  _ca = None
  if _eE:
   pass
  elif _aZ and (not _dB):
   _aV = [0] * self._bU.data['NUMBER_OF_EVSE']
  elif _O:
   if fast:
    self._ew()
    _ca = self._c(self._s(fast, True), fast)
    self._ew()
   if _du:
    if self.wattmeter._bU.data['A'] != 1:
     _Y = 0
    _aV = self._c(_Y, eco)
   elif _cB:
    _aV = self._c(current, eco)
  _be = []
  limits = {}
  held = [None] * count
  for i in range(0, self._bU.data['NUMBER_OF_EVSE']):
   if self.setting._dF != _dF:
    self._B()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self._eH.isEnabledFor(ulogging.DEBUG):
      pass
     continue
    mode = modes.get(i + 1)
    if mode == 'manual':
     _aJ = 0
     source = 'MANUAL'
    elif _eE:
     _aJ, source = self._et[i]
    elif hold or (_O and (_cQ or mode == 'fast') and (not _dB)):
     _aJ = 0
     source = 'EVSE-HOLD' if hold or _ce else 'METER-ERR'
    elif _O:
     if mode == 'fast':
      _aJ = _ca[i]
      source = 'FAST'
     elif _du:
      _aJ = _aV[i]
      source = 'HDO'
     elif _cB:
      _aJ = _aV[i]
      source = 'BALANCE'
     else:
      _aJ = self.setting._Q(i + 1)
      source = 'MANUAL'
    else:
     _aJ = 0
     source = 'CHARGING-OFF'
    held[i] = (_aJ, source)
    self._bm(i + 1, _aJ, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self._M
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'FAST': 'grid', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (_aJ, reason)
     continue
    async with self._ao as e:
     await e.writeEvseRegister(1000, [_aJ], i + 1)
   except Exception as e:
    _be.append('ID {}: {}'.format(i + 1, e))
  if _dB and (not _eE):
   self._et = held
   self._V = _dF
   self._ct = time.ticks_ms()
  self._ax = bool(wifi and _be)
  if limits:
   self._ax = True
   _cE = await self.stations()._cY(limits, _dF)
   if self.setting._dF != _dF:
    self._B()
    return 'EVSE config changed'
   for number in limits:
    result = _cE.get(number)
    self._bU.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self._bU.failed(number, True)
     _be.append('EVSE {} Wi-Fi'.format(number))
   self._p = _dF
   self._al = _bc
   self._ax = bool(_be)
  if wifi:
   self._bN(wifi, _dF)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._eB.poll(self._ao, self.setting, _dF)
   self._bA = time.ticks_diff(time.ticks_ms(), start)
  if _cX:
   _be.append('Wi-Fi EVSE unavailable')
  if _be:
   raise Exception('evse_handler error: {}'.format('; '.join(_be)))
  return 'Read: {}'.format(status)
 def _bm(self, _dZ, current, source):
  state = self._cr('EV_STATE', _dZ)
  cfg = self._cr('ACTUAL_CONFIG_CURRENT', _dZ)
  out = self._cr('ACTUAL_OUTPUT_CURRENT', _dZ)
  last = self._aj.get(_dZ)
  if last != current:
   self._aj[_dZ] = current
   if last is not None and (last == 0) != (current == 0):
    pass
   else:
    pass
  elif self._eH.isEnabledFor(ulogging.DEBUG):
   pass
 def _cr(self, key, _dZ):
  if len(self._bU.data[key]) >= _dZ:
   return self._bU.data[key][_dZ - 1]
  return 0
 def _a(self):
  _br = self.setting.config['chargeMode']
  if _br != self._z:
   self._z = _br
   self._B()
 def _aQ(self):
  data = self.wattmeter._bU.data
  limit = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  for key in ('I1', 'I2', 'I3'):
   value = data[key]
   if value > 32767:
    value -= 65536
   if int(round(value / 100.0)) > limit:
    return True
  return False
 def _ew(self):
  state = (self._G, self._aw, self._A, self._ag, self._aY, self._av, self._ak, self._bl, self._aO)
  self._G, self._aw, self._A, self._ag, self._aY, self._av, self._ak, self._bl, self._aO = self._dP
  self._dP = state
 def _F(self):
  if not self.wattmeter._bV() or self._aQ():
   return False
  kept = self._dg
  if kept is None:
   if self._et is None:
    return False
   spare = self._dP
   self._ew()
   kept = (self._dP, spare, self._ct)
  self._B()
  self._dg = kept
  self._aP = True
  return True
 def _x(self):
  kept, self._dg = (self._dg, None)
  if kept is None or not 0 <= time.ticks_diff(time.ticks_ms(), kept[2]) < 60000:
   return 0
  free = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  data = self.wattmeter._bU.data
  free -= max((int(round((v - 65536 if v > 32767 else v) / 100.0)) for v in (data['I1'], data['I2'], data['I3'])))
  for i, state in enumerate(self._bU.data['EV_STATE']):
   if state in (3, 4):
    free += self._bU.data['ACTUAL_CONFIG_CURRENT'][i]
  fast = max(0, min(kept[1][0], free))
  request = max(0, min(kept[0][0], free - fast))
  self._dP = (request,) + kept[0][1:]
  self._ew()
  self._dP = (fast,) + kept[1][1:]
  return request + fast
 def _B(self):
  self._dg = None
  self._dP = _eQ
  self._et = None
  self._G = 0
  self._aw = 0
  self._A = 0
  self._ag = False
  self._aY = 0
  self._av = 0
  self._ak = 0
 async def _N(self, reg, length, _id):
  try:
   async with self._ao as e:
    receive_data = await e.readEvseRegister(reg, length, _id)
   if reg == 1000 and isinstance(receive_data, (bytes, bytearray)) and (len(receive_data) == 6):
    self._bU.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self._bU.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self._bU.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def _s(self, numbers=None, _cJ=False):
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
  if not _cJ:
   self._M = 'solar' if _cG.startswith('PV-') else 'grid'
  _cl = self._G
  branch = 'IDLE'
  self._aw = self._aw + 1
  _dW = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if _dW * 0.5 + delta < 0:
   self._G = 0
   if self._A == 0:
    pass
   branch = 'PANIC-STOP'
   self._A = 1
  if delta < 0 and self._aw % 2 == 0:
   if '0' == self.setting.config['btn,PHOTOVOLTAIC']:
    self._ag = True
    self._aY = 1
    self._G = self._G + delta
    branch = 'DOWN-STEP(delta)'
   else:
    self._G = self._G - 1
    branch = 'DOWN-1'
    if self._G < 6:
     self._ag = True
     self._aY = 1
     branch = 'DOWN-1+LOCK(req<6)'
   self._aw = 0
  elif self._A > 0:
   self._G = 0
   self._aw = 0
   branch = 'DELAY-HOLD-0'
  elif not self._ag and self._aw % 3 == 0 and (delta >= (1 if _cG.startswith('GRID') else 0)):
   if delta >= 6 and self._f(numbers):
    self._G = self._G + 1
    branch = 'UP-connected'
   elif self._h(numbers):
    self._G = self._G + 1
    branch = 'UP-charging'
   else:
    branch = 'UP-BLOCKED'
   self._aw = 0
  if self._aw >= 3:
   self._aw = 0
  if self._aY >= 30:
   self._aY = 0
   self._ag = False
  if self._ag == True or self._aY > 0:
   self._aY = self._aY + 1
  if self._A > 0:
   self._A = self._A + 1
  if self.setting.config['btn,PHOTOVOLTAIC'] == '0':
   if self._A > 60:
    self._A = 0
  elif self._A > 10:
   self._A = 0
  _bE = 0
  for i in numbers:
   _bE += self.setting._Q(i + 1)
  if self._G > _bE:
   branch = branch + '+CAP'
   self._G = _bE
  if self._G < 0:
   self._G = 0
  if self._ag != self._bl:
   self._bl = self._ag
  if (self._A > 0) != (self._aO > 0):
   pass
  self._aO = self._A
  if _cl != self._G:
   pass
  elif self._eH.isEnabledFor(ulogging.DEBUG):
   pass
  return self._G
 def _q(self, current, connected):
  if self._ak > 0:
   self._ak -= 1
  active = self._av
  reason = 'KEEP'
  if active > connected:
   active = connected
   reason = 'CLAMP-connected({})'.format(connected)
  possible = int(current // 6)
  if possible > connected:
   possible = connected
  if possible < active:
   if active > 1:
    self._ak = 20
   active = possible
   reason = 'DOWN'
  elif possible > active:
   if active == 0:
    active = 1
    reason = 'UP-FIRST'
   else:
    need = 6 * (active + 1) + 2
    if self._ak > 0:
     reason = 'UP-BLOCKED-HOLD'
    elif current < need:
     reason = 'UP-BLOCKED-MARGIN'
    else:
     active += 1
     reason = 'UP'
  self._av = active
  return (active, reason)
 def _c(self, current, numbers=None):
  if numbers is None:
   numbers = range(0, self._bU.data['NUMBER_OF_EVSE'])
  connected = []
  for i in numbers:
   if self._cr('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  _az = self._av
  active, reason = self._q(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  _t = [0] * self._bU.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   _t[i] = share
  _ds = self._eH.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self._bU.data['NUMBER_OF_EVSE']):
   _bZ = self.setting._Q(i + 1)
   if _t[i] > _bZ:
    if _ds:
     caps.append('EVSE{}({}->{})'.format(i + 1, _t[i], _bZ))
    _t[i] = _bZ
  if active != _az:
   pass
  elif _ds:
   pass
  return _t
 def _f(self, numbers=None):
  for i in range(0, self._bU.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._cr('EV_STATE', i + 1) == 2:
    return True
  return False
 def _h(self, numbers=None):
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
