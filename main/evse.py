import json
import time
from gc import collect
import ulogging
from main.evse_rs485 import _aq
collect()
_eF = (0, 0, 0, False, 0, 0, 0, False, 0)
class Evse:
 def __init__(self, wattmeter, evse, __config__, wifi=None):
  self._al = evse
  self._bQ = _cl()
  self.setting = __config__
  self.wattmeter = wattmeter
  self._fd = wifi
  self._cq = None
  self._eq = _aq()
  self._bx = 0
  self._ad = False
  self._aV = 0
  self._z = 0
  self._at = 0
  self._E = 0
  self._y = self.setting.config['chargeMode']
  self._ag = {}
  self._as = 0
  self._ah = 0
  self._bi = False
  self._aL = 0
  self._aM = False
  self._au = False
  self._p = None
  self._ai = None
  self._K = 'balance'
  self._dH = _eF
  self._dG = {}
  self._ek = 0
  self._T = None
  self._ej = None
  self._ew = ulogging.getLogger('Evse')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._ew.setLevel(ulogging.DEBUG)
  else:
   self._ew.setLevel(ulogging.INFO)
 def stations(self):
  if self._cq is None:
   from main.evse_wifi import _aK
   self._cq = _aK(self._fd, self.setting)
  return self._cq
 def snapshot(self):
  data = {k: v[:] if isinstance(v, list) else v for k, v in self._bQ.data.items()}
  data['EVSE_RS485'] = self._eq.snapshot(self.setting.links)
  if self._ai is not None:
   age = time.ticks_diff(time.ticks_ms(), self._ai)
   if self.setting._dy != self._p or not 0 <= age < self._cq._dr:
    data['EVSE_TELEMETRY'] = [None] * data['NUMBER_OF_EVSE']
  return data
 async def evse_handler(self):
  self._bx = 0
  self._a()
  count = int(self.setting.config['in,EVSE-NUMBER'])
  _dy = self.setting._dy
  status = ['FAILED_READ'] * count
  wifi = {}
  self._bQ.resize(count)
  self._eq.resize(count, self.setting.links)
  for i in range(count):
   if i + 1 in self.setting.links:
    wifi[i + 1] = self.setting.links[i + 1]
    continue
   self._bQ.data['EVSE_TELEMETRY'][i] = None
   try:
    status[i] = await self._L(1000, 3, _id=i + 1)
   except Exception as e:
    pass
   _ea = self._bQ.data['EV_STATE'][i] if status[i] == 'SUCCESS_READ' else None
   self._eq._dV(i + 1, _ea)
  _cS = False
  if wifi:
   _aZ = time.ticks_ms()
   _dx = await self.stations()._dw(wifi, _dy)
   for number in wifi:
    if _dx.get(number) is None:
     self._bQ.failed(number, True)
     _cS = True
    else:
     self._bQ.received(number, _dx[number])
     status[number - 1] = 'SUCCESS_READ'
  if _dy != self.setting._dy:
   self._A()
   return 'EVSE config changed'
  modes = self._cq.modes if wifi else {}
  if _cS:
   for number in wifi:
    if number not in modes and number in self._dG:
     modes[number] = self._dG[number]
  if modes != self._dG:
   self._dG = dict(modes)
   self._A()
  fast = [i for i in range(count) if modes.get(i + 1) == 'fast']
  eco = [i for i in range(count) if modes.get(i + 1, 'eco') == 'eco']
  _M = self.setting.config['sw,ENABLE CHARGING'] == '1'
  _dn = self.setting.config['sw,WHEN AC IN: CHARGING'] == '1' and int(self.setting.config['chargeMode']) == 0
  _cw = self.setting.config['sw,ENABLE BALANCING'] == '1'
  _cL = _dn or _cw
  _aW = _M and (_cL or bool(fast))
  hold = self._cq is not None and self._cq.holding()
  _ca = bool(wifi) and (self._au or any((s != 'SUCCESS_READ' for s in status)))
  _du = self.wattmeter._bR() and (not (_aW and _ca)) and (not hold)
  self._ek = self._ek + 1 if _ca else 0
  _et = _aW and _ca and (not hold) and (self._ek <= 2) and (self._ej is not None) and (self._T == _dy) and self.wattmeter._bR() and (not self._aN())
  if _et:
   current = 0
  elif _du:
   if self._aM:
    self._aM = False
   current = self._s(eco)
  else:
   if not self._aM:
    self._aM = True
   self._A()
   current = 0
  _V = int(self.setting.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'])
  if _V > current:
   _V = current
  _aS = None
  _bW = None
  if _et:
   pass
  elif _aW and (not _du):
   _aS = [0] * self._bQ.data['NUMBER_OF_EVSE']
  elif _M:
   if fast:
    self._el()
    _bW = self._c(self._s(fast, True), fast)
    self._el()
   if _dn:
    if self.wattmeter._bQ.data['A'] != 1:
     _V = 0
    _aS = self._c(_V, eco)
   elif _cw:
    _aS = self._c(current, eco)
  _bb = []
  limits = {}
  held = [None] * count
  for i in range(0, self._bQ.data['NUMBER_OF_EVSE']):
   if self.setting._dy != _dy:
    self._A()
    return 'EVSE config changed'
   try:
    if status[i] != 'SUCCESS_READ':
     if self._ew.isEnabledFor(ulogging.DEBUG):
      pass
     continue
    mode = modes.get(i + 1)
    if mode == 'manual':
     _aG = 0
     source = 'MANUAL'
    elif _et:
     _aG, source = self._ej[i]
    elif hold or (_M and (_cL or mode == 'fast') and (not _du)):
     _aG = 0
     source = 'EVSE-HOLD' if hold or _ca else 'METER-ERR'
    elif _M:
     if mode == 'fast':
      _aG = _bW[i]
      source = 'FAST'
     elif _dn:
      _aG = _aS[i]
      source = 'HDO'
     elif _cw:
      _aG = _aS[i]
      source = 'BALANCE'
     else:
      _aG = self.setting._O(i + 1)
      source = 'MANUAL'
    else:
     _aG = 0
     source = 'CHARGING-OFF'
    held[i] = (_aG, source)
    self._bj(i + 1, _aG, source)
    if i + 1 in wifi:
     if source == 'BALANCE':
      reason = self._K
     else:
      reason = {'EVSE-HOLD': 'hold', 'METER-ERR': 'meter', 'HDO': 'hdo', 'FAST': 'grid', 'CHARGING-OFF': 'off', 'MANUAL': 'manual'}[source]
     limits[i + 1] = (_aG, reason)
     continue
    async with self._al as e:
     await e.writeEvseRegister(1000, [_aG], i + 1)
   except Exception as e:
    _bb.append('ID {}: {}'.format(i + 1, e))
  if _du and (not _et):
   self._ej = held
   self._T = _dy
  self._au = bool(wifi and _bb)
  if limits:
   self._au = True
   _cz = await self.stations()._cT(limits, _dy)
   if self.setting._dy != _dy:
    self._A()
    return 'EVSE config changed'
   for number in limits:
    result = _cz.get(number)
    self._bQ.data['EVSE_TELEMETRY'][number - 1] = result if isinstance(result, dict) else None
    if not result:
     self._bQ.failed(number, True)
     _bb.append('EVSE {} Wi-Fi'.format(number))
   self._p = _dy
   self._ai = _aZ
   self._au = bool(_bb)
  if count > len(wifi):
   start = time.ticks_ms()
   await self._eq.poll(self._al, self.setting, _dy)
   self._bx = time.ticks_diff(time.ticks_ms(), start)
  if _cS:
   _bb.append('Wi-Fi EVSE unavailable')
  if _bb:
   raise Exception('evse_handler error: {}'.format('; '.join(_bb)))
  return 'Read: {}'.format(status)
 def _bj(self, _dQ, current, source):
  state = self._cn('EV_STATE', _dQ)
  cfg = self._cn('ACTUAL_CONFIG_CURRENT', _dQ)
  out = self._cn('ACTUAL_OUTPUT_CURRENT', _dQ)
  last = self._ag.get(_dQ)
  if last != current:
   self._ag[_dQ] = current
   if last is not None and (last == 0) != (current == 0):
    pass
   else:
    pass
  elif self._ew.isEnabledFor(ulogging.DEBUG):
   pass
 def _cn(self, key, _dQ):
  if len(self._bQ.data[key]) >= _dQ:
   return self._bQ.data[key][_dQ - 1]
  return 0
 def _a(self):
  _bo = self.setting.config['chargeMode']
  if _bo != self._y:
   self._y = _bo
   self._A()
 def _aN(self):
  data = self.wattmeter._bQ.data
  limit = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  for key in ('I1', 'I2', 'I3'):
   value = data[key]
   if value > 32767:
    value -= 65536
   if int(round(value / 100.0)) > limit:
    return True
  return False
 def _el(self):
  state = (self._E, self._at, self._z, self._ad, self._aV, self._as, self._ah, self._bi, self._aL)
  self._E, self._at, self._z, self._ad, self._aV, self._as, self._ah, self._bi, self._aL = self._dH
  self._dH = state
 def _A(self):
  self._dH = _eF
  self._ej = None
  self._E = 0
  self._at = 0
  self._z = 0
  self._ad = False
  self._aV = 0
  self._as = 0
  self._ah = 0
 async def _L(self, reg, length, _id):
  try:
   async with self._al as e:
    receive_data = await e.readEvseRegister(reg, length, _id)
   if reg == 1000 and isinstance(receive_data, (bytes, bytearray)) and (len(receive_data) == 6):
    self._bQ.received(_id, [receive_data[n] << 8 | receive_data[n + 1] for n in (0, 2, 4)])
    return 'SUCCESS_READ'
   self._bQ.failed(_id)
   return 'Timed out waiting for result.'
  except Exception as e:
   self._bQ.failed(_id)
   raise Exception('__readEvse_data error: {}'.format(e))
 def _s(self, numbers=None, _cE=False):
  if numbers is None:
   numbers = range(0, self._bQ.data['NUMBER_OF_EVSE'])
  delta = 0
  i1 = self.wattmeter._bQ.data['I1']
  if i1 > 32767:
   i1 -= 65536
  i2 = self.wattmeter._bQ.data['I2']
  if i2 > 32767:
   i2 -= 65536
  i3 = self.wattmeter._bQ.data['I3']
  if i3 > 32767:
   i3 -= 65536
  _bv = int(round(max(i1, i2, i3) / 100.0))
  _by = i1 + i2 + i3
  _bm = int(round(_by / 300))
  _bs = int(self.setting.config['in,PV-GRID-ASSIST-A'])
  if _bs == 0:
   _bs = -1
  hdo = False
  if 1 == self.wattmeter._bQ.data['A'] and 1 == int(self.setting.config['sw,WHEN AC IN: CHARGING']):
   hdo = True
  if not _cE and self.setting.config['btn,PHOTOVOLTAIC'] == '1' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bs - int(round(i1 / 100.0))
   _cB = 'PV-L1'
  elif not _cE and self.setting.config['btn,PHOTOVOLTAIC'] == '2' and (hdo == False) and (int(self.setting.config['chargeMode']) == 0):
   delta = _bs - _bm
   _cB = 'PV-AVG'
  else:
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bv
   _cB = 'GRID'
  if _bv > int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']):
   delta = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A']) - _bv
   _cB = 'GRID-OVERLOAD'
  if not _cE:
   self._K = 'solar' if _cB.startswith('PV-') else 'grid'
  _ch = self._E
  branch = 'IDLE'
  self._at = self._at + 1
  _dN = int(self.setting.config['in,MAX-CURRENT-FROM-GRID-A'])
  if _dN * 0.5 + delta < 0:
   self._E = 0
   if self._z == 0:
    pass
   branch = 'PANIC-STOP'
   self._z = 1
  if delta < 0 and self._at % 2 == 0:
   if '0' == self.setting.config['btn,PHOTOVOLTAIC']:
    self._ad = True
    self._aV = 1
    self._E = self._E + delta
    branch = 'DOWN-STEP(delta)'
   else:
    self._E = self._E - 1
    branch = 'DOWN-1'
    if self._E < 6:
     self._ad = True
     self._aV = 1
     branch = 'DOWN-1+LOCK(req<6)'
   self._at = 0
  elif self._z > 0:
   self._E = 0
   self._at = 0
   branch = 'DELAY-HOLD-0'
  elif not self._ad and self._at % 3 == 0 and (delta >= (1 if _cB.startswith('GRID') else 0)):
   if delta >= 6 and self._f(numbers):
    self._E = self._E + 1
    branch = 'UP-connected'
   elif self._h(numbers):
    self._E = self._E + 1
    branch = 'UP-charging'
   else:
    branch = 'UP-BLOCKED'
   self._at = 0
  if self._at >= 3:
   self._at = 0
  if self._aV >= 30:
   self._aV = 0
   self._ad = False
  if self._ad == True or self._aV > 0:
   self._aV = self._aV + 1
  if self._z > 0:
   self._z = self._z + 1
  if self.setting.config['btn,PHOTOVOLTAIC'] == '0':
   if self._z > 60:
    self._z = 0
  elif self._z > 10:
   self._z = 0
  _bB = 0
  for i in numbers:
   _bB += self.setting._O(i + 1)
  if self._E > _bB:
   branch = branch + '+CAP'
   self._E = _bB
  if self._E < 0:
   self._E = 0
  if self._ad != self._bi:
   self._bi = self._ad
  if (self._z > 0) != (self._aL > 0):
   pass
  self._aL = self._z
  if _ch != self._E:
   pass
  elif self._ew.isEnabledFor(ulogging.DEBUG):
   pass
  return self._E
 def _q(self, current, connected):
  if self._ah > 0:
   self._ah -= 1
  active = self._as
  reason = 'KEEP'
  if active > connected:
   active = connected
   reason = 'CLAMP-connected({})'.format(connected)
  possible = int(current // 6)
  if possible > connected:
   possible = connected
  if possible < active:
   if active > 1:
    self._ah = 20
   active = possible
   reason = 'DOWN'
  elif possible > active:
   if active == 0:
    active = 1
    reason = 'UP-FIRST'
   else:
    need = 6 * (active + 1) + 2
    if self._ah > 0:
     reason = 'UP-BLOCKED-HOLD'
    elif current < need:
     reason = 'UP-BLOCKED-MARGIN'
    else:
     active += 1
     reason = 'UP'
  self._as = active
  return (active, reason)
 def _c(self, current, numbers=None):
  if numbers is None:
   numbers = range(0, self._bQ.data['NUMBER_OF_EVSE'])
  connected = []
  for i in numbers:
   if self._cn('EV_STATE', i + 1) in (2, 3, 4):
    connected.append(i)
  _aw = self._as
  active, reason = self._q(current, len(connected))
  share = 0
  if active > 0:
   share = int(current // active)
  _t = [0] * self._bQ.data['NUMBER_OF_EVSE']
  for i in connected[:active]:
   _t[i] = share
  _dl = self._ew.isEnabledFor(ulogging.DEBUG)
  caps = []
  for i in range(0, self._bQ.data['NUMBER_OF_EVSE']):
   _bV = self.setting._O(i + 1)
   if _t[i] > _bV:
    if _dl:
     caps.append('EVSE{}({}->{})'.format(i + 1, _t[i], _bV))
    _t[i] = _bV
  if active != _aw:
   pass
  elif _dl:
   pass
  return _t
 def _f(self, numbers=None):
  for i in range(0, self._bQ.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._cn('EV_STATE', i + 1) == 2:
    return True
  return False
 def _h(self, numbers=None):
  for i in range(0, self._bQ.data['NUMBER_OF_EVSE']) if numbers is None else numbers:
   if self._cn('EV_STATE', i + 1) in (3, 4):
    return True
  return False
class _cl:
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
 def failed(self, number, _cF=False):
  i = number - 1
  self.data['EVSE_TELEMETRY'][i] = None
  errors = min(11, self.data['EV_COMM_ERR'][i] + 1)
  if _cF or errors > 10:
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
