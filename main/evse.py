import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import _as
collect()
_ff = (0, 0, 0, False, 0, 0, 0, False, 0)
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self._an = evse
  self._bV = _cq()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._fE = wifi
  self._cy = None
  self.mark = None
  self._eN = _as()
  self._bB = 0
  self._ae = False
  self._aY = 0
  self._y = 0
  self._av = 0
  self._E = 0
  self._x = self.setting.config['chargeMode']
  self._ai = {}
  self._au = 0
  self._aj = 0
  self._bm = False
  self._aN = 0
  self._aO = True
  self._aw = False
  self._k = None
  self._ak = None
  self._eG = {}
  self._U = None
  self._J = 'balance'
  self._dV = _ff
  self._dU = {}
  self._eF = 0
  self._T = None
  self._cu = 0
  self._dT = (0, '')
  self._eD = {}
  self._dg = None
  self._eE = None
  self._eU = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eU.setLevel(ulogging.DEBUG)
  else:
   self._eU.setLevel(ulogging.INFO)
 def stations(self):
  if self._cy is None:
   from main.evse_wifi import _aM
   self._cy = _aM(self._fE, self.setting)
   if self.mark is not None:
    self._cy.mark = self.mark
  return self._cy
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self._bV.data.items()}
  data['EVSE_RS485'] = self._eN.snapshot(self.setting.links)
  if self._ak is not None:
   age = time.ticks_diff(time.ticks_ms(), self._ak)
   if self.setting._dI != self._k or not 0 <= age < self._cy._dA:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  errors = data['EV_COMM_ERR']
  data['EVSE_MISSED'] = errors[:]
  if self.setting._dI == self._U:
   for number, seen in self._eG.items():
    i = number - 1
    if i < len(errors) and errors[i] and (seen[0] < 3) and (0 <= time.ticks_diff(time.ticks_ms(), seen[1]) < self._cy._dA):
     errors[i] = 0
     data['ACTUAL_CONFIG_CURRENT'][i] = seen[2]
     data['ACTUAL_OUTPUT_CURRENT'][i] = seen[3]
     data['EV_STATE'][i] = seen[4]
     data['EVSE_TELEMETRY'][i] = seen[5]
  return data
 def _bO(self, wifi, _dI):
  if _dI != self._U:
   self._eG = {}
   self._U = _dI
  data = self._bV.data
  for number in wifi:
   i = number - 1
   if data['EV_COMM_ERR'][i]:
    if number in self._eG:
     seen = self._eG[number]
     self._eG[number] = (min(3, seen[0] + 1),) + seen[1:]
   else:
    self._eG[number] = (0, time.ticks_ms(), data['ACTUAL_CONFIG_CURRENT'][i], data['ACTUAL_OUTPUT_CURRENT'][i], data['EV_STATE'][i], data['EVSE_TELEMETRY'][i])
 async def evse_handler(self):
  self._bB = 0
  self._a()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  _dI = self.setting._dI
  status = ['FAILED_READ'] * count
  wifi = {}
  self._bV.resize(count)
  self._eN.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self._bV.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self._K(1000, 3, _id=i + 1)
   except Exception as e:
    pass
   _eu = self._bV.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._eN._eo(i + 1, _eu)
  _cX = False
  if wifi:
   _bc = time.ticks_ms()
   _dH = await self.stations()._dG(wifi, _dI)
   for number in wifi:
    if _dH.get(number) is None:
     self._bV.failed(number, True)
     _cX = True
    else:
     self._bV.received(number, _dH[number])
     status[number - 1] = 'SUCCESS_READ'
  if _dI != self.setting._dI:
   self._z()
   return 'EVSE config changed'
  modes = self._cy.modes if wifi else {}
  if _cX:
   for number in wifi:
    if number not in modes and number in self._dU:
     modes[number] = self._dU[number]
  if modes != self._dU:
   self._dU = dict(modes)
   self._z()
  fast = [i for i in range(count) if modes.get(i + 1) == 'fast']
  eco = [i for i in range(count) if modes.get(i + 1, 'eco') == 'eco']
  _L = self.setting.config['sw,ENABLE CHARGING'] == '1'
  _dw = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == 0
  _cC = self.setting.config['sw,ENABLE BALANCING'] == '1'
  _cQ = _dw or _cC
  _aZ = _L and (_cQ or bool(fast))
  hold = self._cy is not None and self._cy.holding()
  _cf = bool(wifi) and (self._aw or any((s != 'SUCCESS_READ' for s in status)))
  if _cf and count == 1 and (status[0] == 'SUCCESS_READ') and (not hold) and (self._eF >= 2) and self._D():
   _cf = False
  _dE = self.wattmeter._bW() and (not (_aZ and _cf)) and (not hold)
  self._eF = self._eF + 1 if _cf else 0
  _eQ = _aZ and _cf and (not hold) and (self._eF <= 2) and (self._eE is not None) and (self._T == _dI) and self.wattmeter._bW() and (not self._aP())
  if _eQ:
   current = 0
  elif _dE:
   if self._aO:
    self._aO = False
    _er = self._u(eco, fast)
   current = self._p(eco)
   self._eD = {'BALANCE': self._bl(eco)}
  else:
   if not self._aO:
    self._aO = True
   if hold or not _cf or (not self._D()):
    self._z()
   self._eD = {}
   current = 0
  _W = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if _W > current:
   _W = current
  _aV = None
  _cb = None
  if _eQ:
   pass
  elif _aZ and (not _dE):
   _aV = [0] * self._bV.data['NUMBER_OF_EVSE']
  elif _L:
   if fast:
    self._eH()
    _cb = self._c(self._p(fast, True), fast)
    self._eD['FAST'] = self._bl(fast)
    self._eH()
   if _dw:
    if self.wattmeter._bV.data['A'] != 1:
     _W = 0
    _aV = self._c(_W, eco)
   elif _cC:
    _aV = self._c(current, eco)
  _be = []
  limits = {}
  held = [None] * count
  for i in range(0, self._bV.data['NUMBER_OF_EVSE']):
   if self.setting._dI != _dI:
    self._z()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self._eU.isEnabledFor(ulogging.DEBUG):
      pass
     continue
    mode = modes.get(i + 1)
    if mode == 'manual':
     _aI = 0
     source = 'MANUAL'
    elif _eQ:
     _aI, source = self._eE[i]
    elif hold or (_L and (_cQ or mode == 'fast') and (not _dE)):
     _aI = 0
     source = 'EVSE-HOLD' if hold or _cf else 'METER-ERR'
    elif _L:
     if mode == 'fast':
      _aI = _cb[i]
      source = 'FAST'
     elif _dw:
      _aI = _aV[i]
      source = 'HDO'
     elif _cC:
      _aI = _aV[i]
      source = 'BALANCE'
     else:
      _aI = self.setting._N(i + 1)
      source = 'MANUAL'
    else:
     _aI = 0
     source = 'CHARGING-OFF'
    held[i] = (_aI, source)
    self._bn(i + 1, _aI, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self._J
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'FAST': 'grid', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (_aI, reason, self._eD.get(source))
     continue
    async with self._an as e:
     await e.writeEvseRegister(1000, [_aI], i + 1)
   except Exception as e:
    _be.append('ID {}: {}'.format(i + 1, e))
  if _dE and (not _eQ):
   self._eE = held
   self._T = _dI
   self._cu = time.ticks_ms()
  self._aw = bool(wifi and _be)
  if limits:
   self._aw = True
   _cF = await self.stations()._cY(limits, _dI)
   if self.setting._dI != _dI:
    self._z()
    return 'EVSE config changed'
   for number in limits:
    result = _cF.get(number)
    self._bV.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self._bV.failed(number, True)
     _be.append('EVSE {} Wi-Fi'.format(number))
   self._k = _dI
   self._ak = _bc
   self._aw = bool(_be)
  if wifi:
   self._bO(wifi, _dI)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._eN.poll(self._an, self.setting, _dI)
   self._bB = time.ticks_diff(time.ticks_ms(), start)
  if _cX:
   _be.append('Wi-Fi EVSE unavailable')
  if _be:
   raise Exception('evse_handler error: {}'.format('; '.join(_be)))
  return 'Read: {}'.format(status)
 def _bn(self, _ej, current, source):
  state = self._ct('EV_STATE', _ej)
  cfg = self._ct('ACTUAL_CONFIG_CURRENT', _ej)
  out = self._ct('ACTUAL_OUTPUT_CURRENT', _ej)
  last = self._ai.get(_ej)
  if last != current:
   self._ai[_ej] = current
   if last is not None and (last == 0) != (current == 0):
    pass
   else:
    pass
  elif self._eU.isEnabledFor(ulogging.DEBUG):
   pass
 def _ct(self, key, _ej):
  if len(self._bV.data[key]) >= _ej:
   return self._bV.data[key][_ej - 1]
  return 0
 def _a(self):
  _bs = self.setting.config['chargeMode']
  if _bs != self._x:
   self._x = _bs
   self._z()
 def _aP(self):
  data = self.wattmeter._bV.data
  limit = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  for key in ('I1', 'I2', 'I3'):
   value = data[key]
   if value > 32767:
    value -= 65536
   if int(round(value / 100.0)) > limit:
    return True
  return False
 def _bl(self, numbers):
  free, source = self._dT
  data = self._bV.data
  for i in numbers:
   if self._ct('EV_STATE', i + 1) not in (3, 4):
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
 def _eH(self):
  state = (self._E, self._av, self._y, self._ae, self._aY, self._au, self._aj, self._bm, self._aN)
  self._E, self._av, self._y, self._ae, self._aY, self._au, self._aj, self._bm, self._aN = self._dV
  self._dV = state
 def _D(self):
  if not self.wattmeter._bW() or self._aP():
   return False
  kept = self._dg
  if kept is None:
   if self._eE is None:
    return False
   spare = self._dV
   self._eH()
   kept = (self._dV, spare, self._cu)
  self._z()
  self._dg = kept
  self._aO = True
  return True
 def _ah(self, numbers):
  data = self._bV.data
  amps = [data['ACTUAL_CONFIG_CURRENT'][i] for i in numbers if i + 1 in self.setting.links and self._ct('EV_STATE', i + 1) in (3, 4)]
  return (sum(amps), 0, 0, False, 0, len(amps), 0, False, 0)
 def _u(self, eco, fast):
  kept, self._dg = (self._dg, None)
  if kept is None or not 0 <= time.ticks_diff(time.ticks_ms(), kept[2]) < 60000:
   kept = (self._ah(eco), self._ah(fast))
   if not kept[0][0] and (not kept[1][0]):
    return 0
  free = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  data = self.wattmeter._bV.data
  free -= max((int(round((v - 65536 if v > 32767 else v) / 100.0)) for v in (data['I1'], data['I2'], data['I3'])))
  for i, state in enumerate(self._bV.data['EV_STATE']):
   if state in (3, 4):
    free += self._bV.data['ACTUAL_CONFIG_CURRENT'][i]
  ready = max(0, min(kept[1][0], free))
  request = max(0, min(kept[0][0], free - ready))
  self._dV = (request,) + kept[0][1:]
  self._eH()
  self._dV = (ready,) + kept[1][1:]
  return request + ready
 def _z(self):
  self._dg = None
  self._dV = _ff
  self._eE = None
  self._E = 0
  self._av = 0
  self._y = 0
  self._ae = False
  self._aY = 0
  self._au = 0
  self._aj = 0
 async def _K(self, reg, length, _id):
  try:
   async with self._an as e:
    receive_data = await e.readEvseRegister(reg, length, _id)
   if reg == 1000 and isinstance(receive_data, (bytes, bytearray)) and (len(receive_data) == 6):
    self._bV.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self._bV.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self._bV.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def _p(self, numbers=None, _cK=False):
  if numbers is None:
   numbers = range(0, self._bV.data['NUMBER_OF_EVSE'])
  delta = 0
  i1 = self.wattmeter._bV.data['I1']
  if i1 > 32767:
   i1 -= 65536
  i2 = self.wattmeter._bV.data['I2']
  if i2 > 32767:
   i2 -= 65536
  i3 = self.wattmeter._bV.data['I3']
  if i3 > 32767:
   i3 -= 65536
  _bA = int(round(max(i1, i2, i3) / 100.0))
  _bC = i1 + i2 + i3
  _bq = int(round(_bC / 300))
  _bx = int(self.setting.config['in,PV-GRID-ASSIST-A'])
  if _bx == 0:
   _bx = -1
  hdo = False
  if 1 == self.wattmeter._bV.data['A'] and 1 == int(self.setting.config['sw,WHEN AC IN: CHARGING']):
   hdo = True
  if not _cK and self.setting.config['btn,PHOTOVOLTAIC'] == '1' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bx - int(round(i1 / 100.0))
   _cH = 'PV-L1'
  elif not _cK and self.setting.config['btn,PHOTOVOLTAIC'] == '2' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bx - _bq
   _cH = 'PV-AVG'
  else:
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bA
   _cH = 'GRID'
  if _bA > int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']):
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bA
   _cH = 'GRID-OVERLOAD'
  self._dT = (delta, _cH)
  if not _cK:
   self._J = 'solar' if _cH.startswith('PV-') else 'grid'
  _cm = self._E
  branch = 'IDLE'
  self._av = self._av + 1
  _eg = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if _eg * 0.5 + delta < 0:
   self._E = 0
   if self._y == 0:
    pass
   branch = 'PANIC-STOP'
   self._y = 1
  if delta < 0 and self._av % 2 == 0:
   if '0' == self.setting.config['btn,PHOTOVOLTAIC']:
    self._ae = True
    self._aY = 1
    self._E = self._E + delta
    branch = 'DOWN-STEP(delta)'
   else:
    self._E = self._E - 1
    branch = 'DOWN-1'
    if self._E < 6:
     self._ae = True
     self._aY = 1
     branch = 'DOWN-1+LOCK(req<6)'
   self._av = 0
  elif self._y > 0:
   self._E = 0
   self._av = 0
   branch = 'DELAY-HOLD-0'
  elif not self._ae and self._av % 3 == 0 and (delta >= (1 if _cH.startswith('GRID') else 0)):
   if delta >= 6 and self._e(numbers):
    self._E = self._E + 1
    branch = 'UP-connected'
   elif self._f(numbers):
    self._E = self._E + 1
    branch = 'UP-charging'
   else:
    branch = 'UP-BLOCKED'
   self._av = 0
  if _cH == 'GRID' and delta >= 6 > self._E and (not self._ae) and (self._y == 0) and (not self._dV[0]) and self._S(numbers):
   self._E = 6
   branch = 'UP-START'
  if self._av >= 3:
   self._av = 0
  if self._aY >= 30:
   self._aY = 0
   self._ae = False
  if self._ae == True or self._aY > 0:
   self._aY = self._aY + 1
  if self._y > 0:
   self._y = self._y + 1
  if self.setting.config['btn,PHOTOVOLTAIC'] == '0':
   if self._y > 60:
    self._y = 0
  elif self._y > 10:
   self._y = 0
  _bF = 0
  for i in numbers:
   _bF += self.setting._N(i + 1)
  if self._E > _bF:
   branch = branch + '+CAP'
   self._E = _bF
  if self._E < 0:
   self._E = 0
  if self._ae != self._bm:
   self._bm = self._ae
  if (self._y > 0) != (self._aN > 0):
   pass
  self._aN = self._y
  if _cm != self._E:
   pass
  elif self._eU.isEnabledFor(ulogging.DEBUG):
   pass
  return self._E
 def _o(self, current, connected):
  if self._aj > 0:
   self._aj -= 1
  active = self._au
  reason = 'KEEP'
  if active > connected:
   active = connected
   reason = 'CLAMP-connected({})'.format(connected)
  possible = int(current // 6)
  if possible > connected:
   possible = connected
  if possible < active:
   if active > 1:
    self._aj = 20
   active = possible
   reason = 'DOWN'
  elif possible > active:
   if active == 0:
    active = 1
    reason = 'UP-FIRST'
   else:
    need = 6 * (active + 1) + 2
    if self._aj > 0:
     reason = 'UP-BLOCKED-HOLD'
    elif current < need:
     reason = 'UP-BLOCKED-MARGIN'
    else:
     active += 1
     reason = 'UP'
  self._au = active
  return (active, reason)
 def _c(self, current, numbers=None):
  if numbers is None:
   numbers = range(0, self._bV.data['NUMBER_OF_EVSE'])
  connected = []
  for i in numbers:
   if self._ct('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  _ay = self._au
  active, reason = self._o(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  _q = [0] * self._bV.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   _q[i] = share
  _du = self._eU.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self._bV.data['NUMBER_OF_EVSE']):
   _ca = self.setting._N(i + 1)
   if _q[i] > _ca:
    if _du:
     caps.append('EVSE{}({}->{})'.format(i + 1, _q[i], _ca))
    _q[i] = _ca
  if active != _ay:
   pass
  elif _du:
   pass
  return _q
 def _e(self, numbers=None):
  for i in range(0, self._bV.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._ct('EV_STATE', i + 1) == 2:
    return True
  return False
 def _S(self, numbers):
  for i in numbers:
   state = self._ct('EV_STATE', i + 1)
   if state == 2 or (state in (3, 4) and self._ct('ACTUAL_CONFIG_CURRENT', i + 1) < 6):
    return True
  return False
 def _f(self, numbers=None):
  for i in range(0, self._bV.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._ct('EV_STATE', i + 1) in (3, 4):
    return True
  return False
class _cq:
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
 def failed(self, number, _cL=False):
  i = number - 1
  self.data['EVSE_TELEMETRY'][i] = None
  errors = min(11, self.data['EV_COMM_ERR'][i] + 1)
  if _cL or errors > 10:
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
