import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import _at
collect()
_eU = (0, 0, 0, False, 0, 0, 0, False, 0)
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self._ao = evse
  self._bW = _cr()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._fs = wifi
  self._cy = None
  self._eF = _at()
  self._bB = 0
  self._ag = False
  self._aY = 0
  self._A = 0
  self._aw = 0
  self._G = 0
  self._z = self.setting.config['chargeMode']
  self._aj = {}
  self._av = 0
  self._ak = 0
  self._bm = False
  self._aO = 0
  self._aP = False
  self._ax = False
  self._p = None
  self._al = None
  self._ez = {}
  self._W = None
  self._M = 'balance'
  self._dS = _eU
  self._dR = {}
  self._ey = 0
  self._V = None
  self._cv = 0
  self._dQ = (0, '')
  self._ew = {}
  self._di = None
  self._ex = None
  self._eL = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eL.setLevel(ulogging.DEBUG)
  else:
   self._eL.setLevel(ulogging.INFO)
 def stations(self):
  if self._cy is None:
   from main.evse_wifi import _aN
   self._cy = _aN(self._fs, self.setting)
  return self._cy
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self._bW.data.items()}
  data['EVSE_RS485'] = self._eF.snapshot(self.setting.links)
  if self._al is not None:
   age = time.ticks_diff(time.ticks_ms(), self._al)
   if self.setting._dH != self._p or not 0 <= age < self._cy._dA:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  errors = data['EV_COMM_ERR']
  data['EVSE_MISSED'] = errors[:]
  if self.setting._dH == self._W:
   for number, seen in self._ez.items():
    i = number - 1
    if i < len(errors) and errors[i] and (seen[0] < 3) and (0 <= time.ticks_diff(time.ticks_ms(), seen[1]) < self._cy._dA):
     errors[i] = 0
     data['ACTUAL_CONFIG_CURRENT'][i] = seen[2]
     data['ACTUAL_OUTPUT_CURRENT'][i] = seen[3]
     data['EV_STATE'][i] = seen[4]
     data['EVSE_TELEMETRY'][i] = seen[5]
  return data
 def _bO(self, wifi, _dH):
  if _dH != self._W:
   self._ez = {}
   self._W = _dH
  data = self._bW.data
  for number in wifi:
   i = number - 1
   if data['EV_COMM_ERR'][i]:
    if number in self._ez:
     seen = self._ez[number]
     self._ez[number] = (min(3, seen[0] + 1),) + seen[1:]
   else:
    self._ez[number] = (0, time.ticks_ms(), data['ACTUAL_CONFIG_CURRENT'][i], data['ACTUAL_OUTPUT_CURRENT'][i], data['EV_STATE'][i], data['EVSE_TELEMETRY'][i])
 async def evse_handler(self):
  self._bB = 0
  self._a()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  _dH = self.setting._dH
  status = ['FAILED_READ'] * count
  wifi = {}
  self._bW.resize(count)
  self._eF.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self._bW.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self._N(1000, 3, _id=i + 1)
   except Exception as e:
    pass
   _en = self._bW.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._eF._eh(i + 1, _en)
  _cZ = False
  if wifi:
   _bc = time.ticks_ms()
   _dG = await self.stations()._dF(wifi, _dH)
   for number in wifi:
    if _dG.get(number) is None:
     self._bW.failed(number, True)
     _cZ = True
    else:
     self._bW.received(number, _dG[number])
     status[number - 1] = 'SUCCESS_READ'
  if _dH != self.setting._dH:
   self._B()
   return 'EVSE config changed'
  modes = self._cy.modes if wifi else {}
  if _cZ:
   for number in wifi:
    if number not in modes and number in self._dR:
     modes[number] = self._dR[number]
  if modes != self._dR:
   self._dR = dict(modes)
   self._B()
  fast = [i for i in range(count) if modes.get(i + 1) == 'fast']
  eco = [i for i in range(count) if modes.get(i + 1, 'eco') == 'eco']
  _O = self.setting.config['sw,ENABLE CHARGING'] == '1'
  _dw = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == 0
  _cD = self.setting.config['sw,ENABLE BALANCING'] == '1'
  _cS = _dw or _cD
  _aZ = _O and (_cS or bool(fast))
  hold = self._cy is not None and self._cy.holding()
  _cg = bool(wifi) and (self._ax or any((s != 'SUCCESS_READ' for s in status)))
  if _cg and count == 1 and (status[0] == 'SUCCESS_READ') and (not hold) and (self._ey >= 2) and self._F():
   _cg = False
  _dD = self.wattmeter._bX() and (not (_aZ and _cg)) and (not hold)
  self._ey = self._ey + 1 if _cg else 0
  _eI = _aZ and _cg and (not hold) and (self._ey <= 2) and (self._ex is not None) and (self._V == _dH) and self.wattmeter._bX() and (not self._aQ())
  if _eI:
   current = 0
  elif _dD:
   if self._aP:
    self._aP = False
    _ek = self._x()
   current = self._s(eco)
   self._ew = {'BALANCE': self._bl(eco)}
  else:
   if not self._aP:
    self._aP = True
   if hold or not _cg or (not self._F()):
    self._B()
   self._ew = {}
   current = 0
  _Y = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if _Y > current:
   _Y = current
  _aV = None
  _cc = None
  if _eI:
   pass
  elif _aZ and (not _dD):
   _aV = [0] * self._bW.data['NUMBER_OF_EVSE']
  elif _O:
   if fast:
    self._eA()
    _cc = self._c(self._s(fast, True), fast)
    self._ew['FAST'] = self._bl(fast)
    self._eA()
   if _dw:
    if self.wattmeter._bW.data['A'] != 1:
     _Y = 0
    _aV = self._c(_Y, eco)
   elif _cD:
    _aV = self._c(current, eco)
  _be = []
  limits = {}
  held = [None] * count
  for i in range(0, self._bW.data['NUMBER_OF_EVSE']):
   if self.setting._dH != _dH:
    self._B()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self._eL.isEnabledFor(ulogging.DEBUG):
      pass
     continue
    mode = modes.get(i + 1)
    if mode == 'manual':
     _aJ = 0
     source = 'MANUAL'
    elif _eI:
     _aJ, source = self._ex[i]
    elif hold or (_O and (_cS or mode == 'fast') and (not _dD)):
     _aJ = 0
     source = 'EVSE-HOLD' if hold or _cg else 'METER-ERR'
    elif _O:
     if mode == 'fast':
      _aJ = _cc[i]
      source = 'FAST'
     elif _dw:
      _aJ = _aV[i]
      source = 'HDO'
     elif _cD:
      _aJ = _aV[i]
      source = 'BALANCE'
     else:
      _aJ = self.setting._Q(i + 1)
      source = 'MANUAL'
    else:
     _aJ = 0
     source = 'CHARGING-OFF'
    held[i] = (_aJ, source)
    self._bn(i + 1, _aJ, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self._M
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'FAST': 'grid', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (_aJ, reason, self._ew.get(source))
     continue
    async with self._ao as e:
     await e.writeEvseRegister(1000, [_aJ], i + 1)
   except Exception as e:
    _be.append('ID {}: {}'.format(i + 1, e))
  if _dD and (not _eI):
   self._ex = held
   self._V = _dH
   self._cv = time.ticks_ms()
  self._ax = bool(wifi and _be)
  if limits:
   self._ax = True
   _cG = await self.stations()._da(limits, _dH)
   if self.setting._dH != _dH:
    self._B()
    return 'EVSE config changed'
   for number in limits:
    result = _cG.get(number)
    self._bW.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self._bW.failed(number, True)
     _be.append('EVSE {} Wi-Fi'.format(number))
   self._p = _dH
   self._al = _bc
   self._ax = bool(_be)
  if wifi:
   self._bO(wifi, _dH)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._eF.poll(self._ao, self.setting, _dH)
   self._bB = time.ticks_diff(time.ticks_ms(), start)
  if _cZ:
   _be.append('Wi-Fi EVSE unavailable')
  if _be:
   raise Exception('evse_handler error: {}'.format('; '.join(_be)))
  return 'Read: {}'.format(status)
 def _bn(self, _ec, current, source):
  state = self._cu('EV_STATE', _ec)
  cfg = self._cu('ACTUAL_CONFIG_CURRENT', _ec)
  out = self._cu('ACTUAL_OUTPUT_CURRENT', _ec)
  last = self._aj.get(_ec)
  if last != current:
   self._aj[_ec] = current
   if last is not None and (last == 0) != (current == 0):
    pass
   else:
    pass
  elif self._eL.isEnabledFor(ulogging.DEBUG):
   pass
 def _cu(self, key, _ec):
  if len(self._bW.data[key]) >= _ec:
   return self._bW.data[key][_ec - 1]
  return 0
 def _a(self):
  _bs = self.setting.config['chargeMode']
  if _bs != self._z:
   self._z = _bs
   self._B()
 def _aQ(self):
  data = self.wattmeter._bW.data
  limit = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  for key in ('I1', 'I2', 'I3'):
   value = data[key]
   if value > 32767:
    value -= 65536
   if int(round(value / 100.0)) > limit:
    return True
  return False
 def _bl(self, numbers):
  free, source = self._dQ
  data = self._bW.data
  for i in numbers:
   if self._cu('EV_STATE', i + 1) not in (3, 4):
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
 def _eA(self):
  state = (self._G, self._aw, self._A, self._ag, self._aY, self._av, self._ak, self._bm, self._aO)
  self._G, self._aw, self._A, self._ag, self._aY, self._av, self._ak, self._bm, self._aO = self._dS
  self._dS = state
 def _F(self):
  if not self.wattmeter._bX() or self._aQ():
   return False
  kept = self._di
  if kept is None:
   if self._ex is None:
    return False
   spare = self._dS
   self._eA()
   kept = (self._dS, spare, self._cv)
  self._B()
  self._di = kept
  self._aP = True
  return True
 def _x(self):
  kept, self._di = (self._di, None)
  if kept is None or not 0 <= time.ticks_diff(time.ticks_ms(), kept[2]) < 60000:
   return 0
  free = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  data = self.wattmeter._bW.data
  free -= max((int(round((v - 65536 if v > 32767 else v) / 100.0)) for v in (data['I1'], data['I2'], data['I3'])))
  for i, state in enumerate(self._bW.data['EV_STATE']):
   if state in (3, 4):
    free += self._bW.data['ACTUAL_CONFIG_CURRENT'][i]
  fast = max(0, min(kept[1][0], free))
  request = max(0, min(kept[0][0], free - fast))
  self._dS = (request,) + kept[0][1:]
  self._eA()
  self._dS = (fast,) + kept[1][1:]
  return request + fast
 def _B(self):
  self._di = None
  self._dS = _eU
  self._ex = None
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
    self._bW.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self._bW.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self._bW.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def _s(self, numbers=None, _cL=False):
  if numbers is None:
   numbers = range(0, self._bW.data['NUMBER_OF_EVSE'])
  delta = 0
  i1 = self.wattmeter._bW.data['I1']
  if i1 > 32767:
   i1 -= 65536
  i2 = self.wattmeter._bW.data['I2']
  if i2 > 32767:
   i2 -= 65536
  i3 = self.wattmeter._bW.data['I3']
  if i3 > 32767:
   i3 -= 65536
  _bA = int(round(max(i1, i2, i3) / 100.0))
  _bC = i1 + i2 + i3
  _bq = int(round(_bC / 300))
  _bx = int(self.setting.config['in,PV-GRID-ASSIST-A'])
  if _bx == 0:
   _bx = -1
  hdo = False
  if 1 == self.wattmeter._bW.data['A'] and 1 == int(self.setting.config['sw,WHEN AC IN: CHARGING']):
   hdo = True
  if not _cL and self.setting.config['btn,PHOTOVOLTAIC'] == '1' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bx - int(round(i1 / 100.0))
   _cI = 'PV-L1'
  elif not _cL and self.setting.config['btn,PHOTOVOLTAIC'] == '2' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bx - _bq
   _cI = 'PV-AVG'
  else:
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bA
   _cI = 'GRID'
  if _bA > int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']):
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bA
   _cI = 'GRID-OVERLOAD'
  self._dQ = (delta, _cI)
  if not _cL:
   self._M = 'solar' if _cI.startswith('PV-') else 'grid'
  _cn = self._G
  branch = 'IDLE'
  self._aw = self._aw + 1
  _dZ = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if _dZ * 0.5 + delta < 0:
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
  elif not self._ag and self._aw % 3 == 0 and (delta >= (1 if _cI.startswith('GRID') else 0)):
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
  _bF = 0
  for i in numbers:
   _bF += self.setting._Q(i + 1)
  if self._G > _bF:
   branch = branch + '+CAP'
   self._G = _bF
  if self._G < 0:
   self._G = 0
  if self._ag != self._bm:
   self._bm = self._ag
  if (self._A > 0) != (self._aO > 0):
   pass
  self._aO = self._A
  if _cn != self._G:
   pass
  elif self._eL.isEnabledFor(ulogging.DEBUG):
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
   numbers = range(0, self._bW.data['NUMBER_OF_EVSE'])
  connected = []
  for i in numbers:
   if self._cu('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  _az = self._av
  active, reason = self._q(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  _t = [0] * self._bW.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   _t[i] = share
  _du = self._eL.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self._bW.data['NUMBER_OF_EVSE']):
   _cb = self.setting._Q(i + 1)
   if _t[i] > _cb:
    if _du:
     caps.append('EVSE{}({}->{})'.format(i + 1, _t[i], _cb))
    _t[i] = _cb
  if active != _az:
   pass
  elif _du:
   pass
  return _t
 def _f(self, numbers=None):
  for i in range(0, self._bW.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._cu('EV_STATE', i + 1) == 2:
    return True
  return False
 def _h(self, numbers=None):
  for i in range(0, self._bW.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._cu('EV_STATE', i + 1) in (3, 4):
    return True
  return False
class _cr:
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
 def failed(self, number, _cM=False):
  i = number - 1
  self.data['EVSE_TELEMETRY'][i] = None
  errors = min(11, self.data['EV_COMM_ERR'][i] + 1)
  if _cM or errors > 10:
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
