import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import _at
collect()
_fe = (0, 0, 0, False, 0, 0, 0, False, 0)
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self._ao = evse
  self._bV = _cq()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._fD = wifi
  self._cz = None
  self.mark = None
  self._eO = _at()
  self._bB = 0
  self._af = False
  self._aY = 0
  self._z = 0
  self._aw = 0
  self._F = 0
  self._y = self.setting.config['chargeMode']
  self._aj = {}
  self._av = 0
  self._ak = 0
  self._bm = False
  self._aO = 0
  self._aP = True
  self._ax = False
  self._o = None
  self._al = None
  self._eH = {}
  self._V = None
  self._L = 'balance'
  self._dX = _fe
  self._dW = {}
  self._eG = 0
  self._U = None
  self._cu = 0
  self._dV = (0, '')
  self._eE = {}
  self._dj = None
  self._eF = None
  self._eU = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eU.setLevel(ulogging.DEBUG)
  else:
   self._eU.setLevel(ulogging.INFO)
 def stations(self):
  if self._cz is None:
   from main.evse_wifi import _aN
   self._cz = _aN(self._fD, self.setting)
   if self.mark is not None:
    self._cz.mark = self.mark
  return self._cz
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self._bV.data.items()}
  data['EVSE_RS485'] = self._eO.snapshot(self.setting.links)
  if self._al is not None:
   age = time.ticks_diff(time.ticks_ms(), self._al)
   if self.setting._dL != self._o or not 0 <= age < self._cz._dD:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  errors = data['EV_COMM_ERR']
  data['EVSE_MISSED'] = errors[:]
  if self.setting._dL == self._V:
   for number, seen in self._eH.items():
    i = number - 1
    if i < len(errors) and errors[i] and (seen[0] < 3) and (0 <= time.ticks_diff(time.ticks_ms(), seen[1]) < self._cz._dD):
     errors[i] = 0
     data['ACTUAL_CONFIG_CURRENT'][i] = seen[2]
     data['ACTUAL_OUTPUT_CURRENT'][i] = seen[3]
     data['EV_STATE'][i] = seen[4]
     data['EVSE_TELEMETRY'][i] = seen[5]
  return data
 def _bO(self, wifi, _dL):
  if _dL != self._V:
   self._eH = {}
   self._V = _dL
  data = self._bV.data
  for number in wifi:
   i = number - 1
   if data['EV_COMM_ERR'][i]:
    if number in self._eH:
     seen = self._eH[number]
     self._eH[number] = (min(3, seen[0] + 1),) + seen[1:]
   else:
    self._eH[number] = (0, time.ticks_ms(), data['ACTUAL_CONFIG_CURRENT'][i], data['ACTUAL_OUTPUT_CURRENT'][i], data['EV_STATE'][i], data['EVSE_TELEMETRY'][i])
 async def evse_handler(self):
  self._bB = 0
  self._a()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  _dL = self.setting._dL
  status = ['FAILED_READ'] * count
  wifi = {}
  self._bV.resize(count)
  self._eO.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self._bV.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self._M(1000, 3, _id=i + 1)
   except Exception as e:
    pass
   _ev = self._bV.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._eO._ep(i + 1, _ev)
  _da = False
  if wifi:
   _bc = time.ticks_ms()
   _dK = await self.stations()._dJ(wifi, _dL)
   for number in wifi:
    if _dK.get(number) is None:
     self._bV.failed(number, True)
     _da = True
    else:
     self._bV.received(number, _dK[number])
     status[number - 1] = 'SUCCESS_READ'
  if _dL != self.setting._dL:
   self._A()
   return 'EVSE config changed'
  modes = self._cz.modes if wifi else {}
  if _da:
   for number in wifi:
    if number not in modes and number in self._dW:
     modes[number] = self._dW[number]
  if modes != self._dW:
   self._dW = dict(modes)
   self._A()
  fast = [i for i in range(count) if modes.get(i + 1) == 'fast']
  eco = [i for i in range(count) if modes.get(i + 1, 'eco') == 'eco']
  _N = self.setting.config['sw,ENABLE CHARGING'] == '1'
  _dz = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == 0
  _cE = self.setting.config['sw,ENABLE BALANCING'] == '1'
  _cT = _dz or _cE
  _aZ = _N and (_cT or bool(fast))
  hold = self._cz is not None and self._cz.holding()
  _cf = bool(wifi) and (self._ax or any((s != 'SUCCESS_READ' for s in status)))
  if _cf and count == 1 and (status[0] == 'SUCCESS_READ') and (not hold) and (self._eG >= 2) and self._E():
   _cf = False
  _dH = self.wattmeter._bW() and (not (_aZ and _cf)) and (not hold)
  self._eG = self._eG + 1 if _cf else 0
  _eR = _aZ and _cf and (not hold) and (self._eG <= 2) and (self._eF is not None) and (self._U == _dL) and self.wattmeter._bW() and (not self._aQ())
  if _eR:
   current = 0
  elif _dH:
   if self._aP:
    self._aP = False
    _es = self._v(eco, fast)
   current = self._q(eco)
   self._eE = {'BALANCE': self._bl(eco)}
  else:
   if not self._aP:
    self._aP = True
   if hold or not _cf or (not self._E()):
    self._A()
   self._eE = {}
   current = 0
  _X = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if _X > current:
   _X = current
  _aV = None
  _cb = None
  if _eR:
   pass
  elif _aZ and (not _dH):
   _aV = [0] * self._bV.data['NUMBER_OF_EVSE']
  elif _N:
   if fast:
    self._eI()
    _cb = self._c(self._q(fast, True), fast)
    self._eE['FAST'] = self._bl(fast)
    self._eI()
   if _dz:
    if self.wattmeter._bV.data['A'] != 1:
     _X = 0
    _aV = self._c(_X, eco)
   elif _cE:
    _aV = self._c(current, eco)
  _be = []
  limits = {}
  held = [None] * count
  for i in range(0, self._bV.data['NUMBER_OF_EVSE']):
   if self.setting._dL != _dL:
    self._A()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self._eU.isEnabledFor(ulogging.DEBUG):
      pass
     continue
    mode = modes.get(i + 1)
    if mode == 'manual':
     _aJ = 0
     source = 'MANUAL'
    elif _eR:
     _aJ, source = self._eF[i]
    elif hold or (_N and (_cT or mode == 'fast') and (not _dH)):
     _aJ = 0
     source = 'EVSE-HOLD' if hold or _cf else 'METER-ERR'
    elif _N:
     if mode == 'fast':
      _aJ = _cb[i]
      source = 'FAST'
     elif _dz:
      _aJ = _aV[i]
      source = 'HDO'
     elif _cE:
      _aJ = _aV[i]
      source = 'BALANCE'
     else:
      _aJ = self.setting._P(i + 1)
      source = 'MANUAL'
    else:
     _aJ = 0
     source = 'CHARGING-OFF'
    held[i] = (_aJ, source)
    self._bn(i + 1, _aJ, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self._L
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'FAST': 'grid', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (_aJ, reason, self._eE.get(source))
     continue
    async with self._ao as e:
     await e.writeEvseRegister(1000, [_aJ], i + 1)
   except Exception as e:
    _be.append('ID {}: {}'.format(i + 1, e))
  if _dH and (not _eR):
   self._eF = held
   self._U = _dL
   self._cu = time.ticks_ms()
  self._ax = bool(wifi and _be)
  if limits:
   self._ax = True
   _cH = await self.stations()._db(limits, _dL)
   if self.setting._dL != _dL:
    self._A()
    return 'EVSE config changed'
   for number in limits:
    result = _cH.get(number)
    self._bV.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self._bV.failed(number, True)
     _be.append('EVSE {} Wi-Fi'.format(number))
   self._o = _dL
   self._al = _bc
   self._ax = bool(_be)
  if wifi:
   self._bO(wifi, _dL)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._eO.poll(self._ao, self.setting, _dL)
   self._bB = time.ticks_diff(time.ticks_ms(), start)
  if _da:
   _be.append('Wi-Fi EVSE unavailable')
  if _be:
   raise Exception('evse_handler error: {}'.format('; '.join(_be)))
  return 'Read: {}'.format(status)
 def _bn(self, _ek, current, source):
  state = self._ct('EV_STATE', _ek)
  cfg = self._ct('ACTUAL_CONFIG_CURRENT', _ek)
  out = self._ct('ACTUAL_OUTPUT_CURRENT', _ek)
  last = self._aj.get(_ek)
  if last != current:
   self._aj[_ek] = current
   if last is not None and (last == 0) != (current == 0):
    pass
   else:
    pass
  elif self._eU.isEnabledFor(ulogging.DEBUG):
   pass
 def _ct(self, key, _ek):
  if len(self._bV.data[key]) >= _ek:
   return self._bV.data[key][_ek - 1]
  return 0
 def _a(self):
  _bs = self.setting.config['chargeMode']
  if _bs != self._y:
   self._y = _bs
   self._A()
 def _aQ(self):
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
  free, source = self._dV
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
 def _eI(self):
  state = (self._F, self._aw, self._z, self._af, self._aY, self._av, self._ak, self._bm, self._aO)
  self._F, self._aw, self._z, self._af, self._aY, self._av, self._ak, self._bm, self._aO = self._dX
  self._dX = state
 def _E(self):
  if not self.wattmeter._bW() or self._aQ():
   return False
  kept = self._dj
  if kept is None:
   if self._eF is None:
    return False
   spare = self._dX
   self._eI()
   kept = (self._dX, spare, self._cu)
  self._A()
  self._dj = kept
  self._aP = True
  return True
 def _ai(self, numbers):
  data = self._bV.data
  amps = [data['ACTUAL_CONFIG_CURRENT'][i] for i in numbers if i + 1 in self.setting.links and self._ct('EV_STATE', i + 1) in (3, 4)]
  return (sum(amps), 0, 0, False, 0, len(amps), 0, False, 0)
 def _v(self, eco, fast):
  kept, self._dj = (self._dj, None)
  if kept is None or not 0 <= time.ticks_diff(time.ticks_ms(), kept[2]) < 60000:
   kept = (self._ai(eco), self._ai(fast))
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
  self._dX = (request,) + kept[0][1:]
  self._eI()
  self._dX = (ready,) + kept[1][1:]
  return request + ready
 def _A(self):
  self._dj = None
  self._dX = _fe
  self._eF = None
  self._F = 0
  self._aw = 0
  self._z = 0
  self._af = False
  self._aY = 0
  self._av = 0
  self._ak = 0
 async def _M(self, reg, length, _id):
  try:
   async with self._ao as e:
    receive_data = await e.readEvseRegister(reg, length, _id)
   if reg == 1000 and isinstance(receive_data, (bytes, bytearray)) and (len(receive_data) == 6):
    self._bV.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self._bV.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self._bV.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def _q(self, numbers=None, _cM=False):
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
  if not _cM and self.setting.config['btn,PHOTOVOLTAIC'] == '1' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bx - int(round(i1 / 100.0))
   _cJ = 'PV-L1'
  elif not _cM and self.setting.config['btn,PHOTOVOLTAIC'] == '2' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bx - _bq
   _cJ = 'PV-AVG'
  else:
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bA
   _cJ = 'GRID'
  if _bA > int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']):
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bA
   _cJ = 'GRID-OVERLOAD'
  self._dV = (delta, _cJ)
  if not _cM:
   self._L = 'solar' if _cJ.startswith('PV-') else 'grid'
  _cm = self._F
  branch = 'IDLE'
  self._aw = self._aw + 1
  _eh = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if _eh * 0.5 + delta < 0:
   self._F = 0
   if self._z == 0:
    pass
   branch = 'PANIC-STOP'
   self._z = 1
  if delta < 0 and self._aw % 2 == 0:
   if '0' == self.setting.config['btn,PHOTOVOLTAIC']:
    self._af = True
    self._aY = 1
    self._F = self._F + delta
    branch = 'DOWN-STEP(delta)'
   else:
    self._F = self._F - 1
    branch = 'DOWN-1'
    if self._F < 6:
     self._af = True
     self._aY = 1
     branch = 'DOWN-1+LOCK(req<6)'
   self._aw = 0
  elif self._z > 0:
   self._F = 0
   self._aw = 0
   branch = 'DELAY-HOLD-0'
  elif not self._af and self._aw % 3 == 0 and (delta >= (1 if _cJ.startswith('GRID') else 0)):
   if delta >= 6 and self._f(numbers):
    self._F = self._F + 1
    branch = 'UP-connected'
   elif self._h(numbers):
    self._F = self._F + 1
    branch = 'UP-charging'
   else:
    branch = 'UP-BLOCKED'
   self._aw = 0
  if self._aw >= 3:
   self._aw = 0
  if self._aY >= 30:
   self._aY = 0
   self._af = False
  if self._af == True or self._aY > 0:
   self._aY = self._aY + 1
  if self._z > 0:
   self._z = self._z + 1
  if self.setting.config['btn,PHOTOVOLTAIC'] == '0':
   if self._z > 60:
    self._z = 0
  elif self._z > 10:
   self._z = 0
  _bF = 0
  for i in numbers:
   _bF += self.setting._P(i + 1)
  if self._F > _bF:
   branch = branch + '+CAP'
   self._F = _bF
  if self._F < 0:
   self._F = 0
  if self._af != self._bm:
   self._bm = self._af
  if (self._z > 0) != (self._aO > 0):
   pass
  self._aO = self._z
  if _cm != self._F:
   pass
  elif self._eU.isEnabledFor(ulogging.DEBUG):
   pass
  return self._F
 def _p(self, current, connected):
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
   numbers = range(0, self._bV.data['NUMBER_OF_EVSE'])
  connected = []
  for i in numbers:
   if self._ct('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  _az = self._av
  active, reason = self._p(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  _s = [0] * self._bV.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   _s[i] = share
  _dx = self._eU.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self._bV.data['NUMBER_OF_EVSE']):
   _ca = self.setting._P(i + 1)
   if _s[i] > _ca:
    if _dx:
     caps.append('EVSE{}({}->{})'.format(i + 1, _s[i], _ca))
    _s[i] = _ca
  if active != _az:
   pass
  elif _dx:
   pass
  return _s
 def _f(self, numbers=None):
  for i in range(0, self._bV.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._ct('EV_STATE', i + 1) == 2:
    return True
  return False
 def _h(self, numbers=None):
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
 def failed(self, number, _cN=False):
  i = number - 1
  self.data['EVSE_TELEMETRY'][i] = None
  errors = min(11, self.data['EV_COMM_ERR'][i] + 1)
  if _cN or errors > 10:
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
