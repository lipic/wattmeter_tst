import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import _au
collect()
_eZ = (0, 0, 0, False, 0, 0, 0, False, 0)
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self._ap = evse
  self._bW = _cr()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._fx = wifi
  self._cz = None
  self.mark = None
  self._eJ = _au()
  self._bC = 0
  self._ag = False
  self._aZ = 0
  self._A = 0
  self._ax = 0
  self._G = 0
  self._z = self.setting.config['chargeMode']
  self._ak = {}
  self._aw = 0
  self._al = 0
  self._bn = False
  self._aP = 0
  self._aQ = True
  self._ay = False
  self._p = None
  self._am = None
  self._eC = {}
  self._W = None
  self._M = 'balance'
  self._dU = _eZ
  self._dT = {}
  self._eB = 0
  self._V = None
  self._cv = 0
  self._dS = (0, '')
  self._ez = {}
  self._dj = None
  self._eA = None
  self._eP = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eP.setLevel(ulogging.DEBUG)
  else:
   self._eP.setLevel(ulogging.INFO)
 def stations(self):
  if self._cz is None:
   from main.evse_wifi import _aO
   self._cz = _aO(self._fx, self.setting)
   if self.mark is not None:
    self._cz.mark = self.mark
  return self._cz
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self._bW.data.items()}
  data['EVSE_RS485'] = self._eJ.snapshot(self.setting.links)
  if self._am is not None:
   age = time.ticks_diff(time.ticks_ms(), self._am)
   if self.setting._dJ != self._p or not 0 <= age < self._cz._dC:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  errors = data['EV_COMM_ERR']
  data['EVSE_MISSED'] = errors[:]
  if self.setting._dJ == self._W:
   for number, seen in self._eC.items():
    i = number - 1
    if i < len(errors) and errors[i] and (seen[0] < 3) and (0 <= time.ticks_diff(time.ticks_ms(), seen[1]) < self._cz._dC):
     errors[i] = 0
     data['ACTUAL_CONFIG_CURRENT'][i] = seen[2]
     data['ACTUAL_OUTPUT_CURRENT'][i] = seen[3]
     data['EV_STATE'][i] = seen[4]
     data['EVSE_TELEMETRY'][i] = seen[5]
  return data
 def _bP(self, wifi, _dJ):
  if _dJ != self._W:
   self._eC = {}
   self._W = _dJ
  data = self._bW.data
  for number in wifi:
   i = number - 1
   if data['EV_COMM_ERR'][i]:
    if number in self._eC:
     seen = self._eC[number]
     self._eC[number] = (min(3, seen[0] + 1),) + seen[1:]
   else:
    self._eC[number] = (0, time.ticks_ms(), data['ACTUAL_CONFIG_CURRENT'][i], data['ACTUAL_OUTPUT_CURRENT'][i], data['EV_STATE'][i], data['EVSE_TELEMETRY'][i])
 async def evse_handler(self):
  self._bC = 0
  self._a()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  _dJ = self.setting._dJ
  status = ['FAILED_READ'] * count
  wifi = {}
  self._bW.resize(count)
  self._eJ.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self._bW.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self._N(1000, 3, _id=i + 1)
   except Exception as e:
    pass
   _eq = self._bW.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._eJ._ek(i + 1, _eq)
  _da = False
  if wifi:
   _bd = time.ticks_ms()
   _dI = await self.stations()._dH(wifi, _dJ)
   for number in wifi:
    if _dI.get(number) is None:
     self._bW.failed(number, True)
     _da = True
    else:
     self._bW.received(number, _dI[number])
     status[number - 1] = 'SUCCESS_READ'
  if _dJ != self.setting._dJ:
   self._B()
   return 'EVSE config changed'
  modes = self._cz.modes if wifi else {}
  if _da:
   for number in wifi:
    if number not in modes and number in self._dT:
     modes[number] = self._dT[number]
  if modes != self._dT:
   self._dT = dict(modes)
   self._B()
  fast = [i for i in range(count) if modes.get(i + 1) == 'fast']
  eco = [i for i in range(count) if modes.get(i + 1, 'eco') == 'eco']
  _O = self.setting.config['sw,ENABLE CHARGING'] == '1'
  _dy = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == 0
  _cE = self.setting.config['sw,ENABLE BALANCING'] == '1'
  _cT = _dy or _cE
  _ba = _O and (_cT or bool(fast))
  hold = self._cz is not None and self._cz.holding()
  _cg = bool(wifi) and (self._ay or any((s != 'SUCCESS_READ' for s in status)))
  if _cg and count == 1 and (status[0] == 'SUCCESS_READ') and (not hold) and (self._eB >= 2) and self._F():
   _cg = False
  _dF = self.wattmeter._bX() and (not (_ba and _cg)) and (not hold)
  self._eB = self._eB + 1 if _cg else 0
  _eM = _ba and _cg and (not hold) and (self._eB <= 2) and (self._eA is not None) and (self._V == _dJ) and self.wattmeter._bX() and (not self._aR())
  if _eM:
   current = 0
  elif _dF:
   if self._aQ:
    self._aQ = False
    _en = self._x(eco, fast)
   current = self._s(eco)
   self._ez = {'BALANCE': self._bm(eco)}
  else:
   if not self._aQ:
    self._aQ = True
   if hold or not _cg or (not self._F()):
    self._B()
   self._ez = {}
   current = 0
  _Y = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if _Y > current:
   _Y = current
  _aW = None
  _cc = None
  if _eM:
   pass
  elif _ba and (not _dF):
   _aW = [0] * self._bW.data['NUMBER_OF_EVSE']
  elif _O:
   if fast:
    self._eD()
    _cc = self._c(self._s(fast, True), fast)
    self._ez['FAST'] = self._bm(fast)
    self._eD()
   if _dy:
    if self.wattmeter._bW.data['A'] != 1:
     _Y = 0
    _aW = self._c(_Y, eco)
   elif _cE:
    _aW = self._c(current, eco)
  _bf = []
  limits = {}
  held = [None] * count
  for i in range(0, self._bW.data['NUMBER_OF_EVSE']):
   if self.setting._dJ != _dJ:
    self._B()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self._eP.isEnabledFor(ulogging.DEBUG):
      pass
     continue
    mode = modes.get(i + 1)
    if mode == 'manual':
     _aK = 0
     source = 'MANUAL'
    elif _eM:
     _aK, source = self._eA[i]
    elif hold or (_O and (_cT or mode == 'fast') and (not _dF)):
     _aK = 0
     source = 'EVSE-HOLD' if hold or _cg else 'METER-ERR'
    elif _O:
     if mode == 'fast':
      _aK = _cc[i]
      source = 'FAST'
     elif _dy:
      _aK = _aW[i]
      source = 'HDO'
     elif _cE:
      _aK = _aW[i]
      source = 'BALANCE'
     else:
      _aK = self.setting._Q(i + 1)
      source = 'MANUAL'
    else:
     _aK = 0
     source = 'CHARGING-OFF'
    held[i] = (_aK, source)
    self._bo(i + 1, _aK, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self._M
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'FAST': 'grid', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (_aK, reason, self._ez.get(source))
     continue
    async with self._ap as e:
     await e.writeEvseRegister(1000, [_aK], i + 1)
   except Exception as e:
    _bf.append('ID {}: {}'.format(i + 1, e))
  if _dF and (not _eM):
   self._eA = held
   self._V = _dJ
   self._cv = time.ticks_ms()
  self._ay = bool(wifi and _bf)
  if limits:
   self._ay = True
   _cH = await self.stations()._db(limits, _dJ)
   if self.setting._dJ != _dJ:
    self._B()
    return 'EVSE config changed'
   for number in limits:
    result = _cH.get(number)
    self._bW.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self._bW.failed(number, True)
     _bf.append('EVSE {} Wi-Fi'.format(number))
   self._p = _dJ
   self._am = _bd
   self._ay = bool(_bf)
  if wifi:
   self._bP(wifi, _dJ)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._eJ.poll(self._ap, self.setting, _dJ)
   self._bC = time.ticks_diff(time.ticks_ms(), start)
  if _da:
   _bf.append('Wi-Fi EVSE unavailable')
  if _bf:
   raise Exception('evse_handler error: {}'.format('; '.join(_bf)))
  return 'Read: {}'.format(status)
 def _bo(self, _ef, current, source):
  state = self._cu('EV_STATE', _ef)
  cfg = self._cu('ACTUAL_CONFIG_CURRENT', _ef)
  out = self._cu('ACTUAL_OUTPUT_CURRENT', _ef)
  last = self._ak.get(_ef)
  if last != current:
   self._ak[_ef] = current
   if last is not None and (last == 0) != (current == 0):
    pass
   else:
    pass
  elif self._eP.isEnabledFor(ulogging.DEBUG):
   pass
 def _cu(self, key, _ef):
  if len(self._bW.data[key]) >= _ef:
   return self._bW.data[key][_ef - 1]
  return 0
 def _a(self):
  _bt = self.setting.config['chargeMode']
  if _bt != self._z:
   self._z = _bt
   self._B()
 def _aR(self):
  data = self.wattmeter._bW.data
  limit = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  for key in ('I1', 'I2', 'I3'):
   value = data[key]
   if value > 32767:
    value -= 65536
   if int(round(value / 100.0)) > limit:
    return True
  return False
 def _bm(self, numbers):
  free, source = self._dS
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
 def _eD(self):
  state = (self._G, self._ax, self._A, self._ag, self._aZ, self._aw, self._al, self._bn, self._aP)
  self._G, self._ax, self._A, self._ag, self._aZ, self._aw, self._al, self._bn, self._aP = self._dU
  self._dU = state
 def _F(self):
  if not self.wattmeter._bX() or self._aR():
   return False
  kept = self._dj
  if kept is None:
   if self._eA is None:
    return False
   spare = self._dU
   self._eD()
   kept = (self._dU, spare, self._cv)
  self._B()
  self._dj = kept
  self._aQ = True
  return True
 def _aj(self, numbers):
  data = self._bW.data
  amps = [data['ACTUAL_CONFIG_CURRENT'][i] for i in numbers if i + 1 in self.setting.links and self._cu('EV_STATE', i + 1) in (3, 4)]
  return (sum(amps), 0, 0, False, 0, len(amps), 0, False, 0)
 def _x(self, eco, fast):
  kept, self._dj = (self._dj, None)
  if kept is None or not 0 <= time.ticks_diff(time.ticks_ms(), kept[2]) < 60000:
   kept = (self._aj(eco), self._aj(fast))
   if not kept[0][0] and (not kept[1][0]):
    return 0
  free = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  data = self.wattmeter._bW.data
  free -= max((int(round((v - 65536 if v > 32767 else v) / 100.0)) for v in (data['I1'], data['I2'], data['I3'])))
  for i, state in enumerate(self._bW.data['EV_STATE']):
   if state in (3, 4):
    free += self._bW.data['ACTUAL_CONFIG_CURRENT'][i]
  ready = max(0, min(kept[1][0], free))
  request = max(0, min(kept[0][0], free - ready))
  self._dU = (request,) + kept[0][1:]
  self._eD()
  self._dU = (ready,) + kept[1][1:]
  return request + ready
 def _B(self):
  self._dj = None
  self._dU = _eZ
  self._eA = None
  self._G = 0
  self._ax = 0
  self._A = 0
  self._ag = False
  self._aZ = 0
  self._aw = 0
  self._al = 0
 async def _N(self, reg, length, _id):
  try:
   async with self._ap as e:
    receive_data = await e.readEvseRegister(reg, length, _id)
   if reg == 1000 and isinstance(receive_data, (bytes, bytearray)) and (len(receive_data) == 6):
    self._bW.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self._bW.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self._bW.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def _s(self, numbers=None, _cM=False):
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
  _bB = int(round(max(i1, i2, i3) / 100.0))
  _bD = i1 + i2 + i3
  _br = int(round(_bD / 300))
  _by = int(self.setting.config['in,PV-GRID-ASSIST-A'])
  if _by == 0:
   _by = -1
  hdo = False
  if 1 == self.wattmeter._bW.data['A'] and 1 == int(self.setting.config['sw,WHEN AC IN: CHARGING']):
   hdo = True
  if not _cM and self.setting.config['btn,PHOTOVOLTAIC'] == '1' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _by - int(round(i1 / 100.0))
   _cJ = 'PV-L1'
  elif not _cM and self.setting.config['btn,PHOTOVOLTAIC'] == '2' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _by - _br
   _cJ = 'PV-AVG'
  else:
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bB
   _cJ = 'GRID'
  if _bB > int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']):
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bB
   _cJ = 'GRID-OVERLOAD'
  self._dS = (delta, _cJ)
  if not _cM:
   self._M = 'solar' if _cJ.startswith('PV-') else 'grid'
  _cn = self._G
  branch = 'IDLE'
  self._ax = self._ax + 1
  _ec = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if _ec * 0.5 + delta < 0:
   self._G = 0
   if self._A == 0:
    pass
   branch = 'PANIC-STOP'
   self._A = 1
  if delta < 0 and self._ax % 2 == 0:
   if '0' == self.setting.config['btn,PHOTOVOLTAIC']:
    self._ag = True
    self._aZ = 1
    self._G = self._G + delta
    branch = 'DOWN-STEP(delta)'
   else:
    self._G = self._G - 1
    branch = 'DOWN-1'
    if self._G < 6:
     self._ag = True
     self._aZ = 1
     branch = 'DOWN-1+LOCK(req<6)'
   self._ax = 0
  elif self._A > 0:
   self._G = 0
   self._ax = 0
   branch = 'DELAY-HOLD-0'
  elif not self._ag and self._ax % 3 == 0 and (delta >= (1 if _cJ.startswith('GRID') else 0)):
   if delta >= 6 and self._f(numbers):
    self._G = self._G + 1
    branch = 'UP-connected'
   elif self._h(numbers):
    self._G = self._G + 1
    branch = 'UP-charging'
   else:
    branch = 'UP-BLOCKED'
   self._ax = 0
  if self._ax >= 3:
   self._ax = 0
  if self._aZ >= 30:
   self._aZ = 0
   self._ag = False
  if self._ag == True or self._aZ > 0:
   self._aZ = self._aZ + 1
  if self._A > 0:
   self._A = self._A + 1
  if self.setting.config['btn,PHOTOVOLTAIC'] == '0':
   if self._A > 60:
    self._A = 0
  elif self._A > 10:
   self._A = 0
  _bG = 0
  for i in numbers:
   _bG += self.setting._Q(i + 1)
  if self._G > _bG:
   branch = branch + '+CAP'
   self._G = _bG
  if self._G < 0:
   self._G = 0
  if self._ag != self._bn:
   self._bn = self._ag
  if (self._A > 0) != (self._aP > 0):
   pass
  self._aP = self._A
  if _cn != self._G:
   pass
  elif self._eP.isEnabledFor(ulogging.DEBUG):
   pass
  return self._G
 def _q(self, current, connected):
  if self._al > 0:
   self._al -= 1
  active = self._aw
  reason = 'KEEP'
  if active > connected:
   active = connected
   reason = 'CLAMP-connected({})'.format(connected)
  possible = int(current // 6)
  if possible > connected:
   possible = connected
  if possible < active:
   if active > 1:
    self._al = 20
   active = possible
   reason = 'DOWN'
  elif possible > active:
   if active == 0:
    active = 1
    reason = 'UP-FIRST'
   else:
    need = 6 * (active + 1) + 2
    if self._al > 0:
     reason = 'UP-BLOCKED-HOLD'
    elif current < need:
     reason = 'UP-BLOCKED-MARGIN'
    else:
     active += 1
     reason = 'UP'
  self._aw = active
  return (active, reason)
 def _c(self, current, numbers=None):
  if numbers is None:
   numbers = range(0, self._bW.data['NUMBER_OF_EVSE'])
  connected = []
  for i in numbers:
   if self._cu('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  _aA = self._aw
  active, reason = self._q(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  _t = [0] * self._bW.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   _t[i] = share
  _dw = self._eP.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self._bW.data['NUMBER_OF_EVSE']):
   _cb = self.setting._Q(i + 1)
   if _t[i] > _cb:
    if _dw:
     caps.append('EVSE{}({}->{})'.format(i + 1, _t[i], _cb))
    _t[i] = _cb
  if active != _aA:
   pass
  elif _dw:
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
