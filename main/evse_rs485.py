import time
def _dI(raw):
 if not isinstance(raw, (bytes, bytearray)) or len(raw) != 20:
  return None
 def word(offset):
  return raw[offset] << 8 | raw[offset + 1]
 fw, _fj, state = (word(0), word(2), word(12))
 if not 0 < fw < 65535 or not 1 <= _fj <= 7 or state > 7:
  return None
 cme, pwm, power = (word(14), word(16), word(18))
 return {'type': 'chargebyte', 'fw': fw, 'protocol': _fj, 'status': word(4), 'state': state, 'cme': cme if cme <= 13 else None, 'pwm': pwm if pwm <= 100 else None, 'offered_w': power * 100 if power != 65535 else None}
async def _av(bus, number, _ea):
 read = getattr(bus, 'readOptional', bus.readEvseRegister)
 sample = _dI(await read(1005, 10, number))
 if sample and sample['protocol'] == 7 and (_ea in (2, 3, 4)):
  try:
   raw = await read(3000, 23, number)
   if isinstance(raw, (bytes, bytearray)) and len(raw) == 46 and (raw[28:30] == b'\x00\x04') and (raw[44:46] == b'\x00\x00') and (raw[0] == 0) and (raw[1] <= 100):
    sample['soc'] = raw[1]
  except Exception:
   pass
 return sample
class _da:
 def __init__(self, _ea):
  self._ea = _ea
  self.ready = False
  self.sample = None
  self.fw = None
  self.at = None
  self._ey = 0
 def due(self, now):
  if not self.ready:
   return False
  if self.fw is not None or self.at is None:
   return True
  delay = 30000 if self._ey == 1 else 300000
  age = time.ticks_diff(now, self.at)
  return age < 0 or age >= delay
 def update(self, sample):
  self.at = time.ticks_ms()
  self.sample = sample
  if sample:
   self.fw = sample['fw']
   self._ey = 0
  else:
   self._ey = min(2, self._ey + 1)
   if self._ey >= 2:
    self.fw = None
 def view(self, now):
  if self._ea is None:
   return {'type': 'offline'}
  if self.sample and 0 <= time.ticks_diff(now, self.at) < 15000:
   return self.sample
  if self.fw is not None:
   return {'type': 'chargebyte', 'fw': self.fw}
  return {'type': 'basic' if self._ey else 'detecting'}
class _aq:
 def __init__(self):
  self._eV = []
  self._eS = 0
 def resize(self, count, links):
  del self._eV[count:]
  while len(self._eV) < count:
   self._eV.append(None)
  for i in range(count):
   if i + 1 in links:
    self._eV[i] = None
 def _dV(self, number, _ea):
  row = self._eV[number - 1]
  if row is None or row._ea is None or _ea is None:
   self._eV[number - 1] = _da(_ea)
  else:
   row.ready = True
   if row._ea != _ea:
    row._ea = _ea
    row.sample = None
 async def poll(self, interface, setting, _dy):
  count = len(self._eV)
  sent = 0
  for _ in range(count):
   i = self._eS % count
   self._eS = i + 1
   row = self._eV[i]
   if row is None or not row.due(time.ticks_ms()):
    continue
   if setting._dy != _dy:
    return
   try:
    lock = getattr(interface, 'lock', None)
    if lock and lock.locked():
     return
    async with interface as bus:
     sample = await _av(bus, i + 1, row._ea)
   except Exception:
    sample = None
   if setting._dy != _dy:
    return
   row.update(sample)
   sent += 1
   if not sample or sent >= 2:
    return
 def snapshot(self, links):
  now = time.ticks_ms()
  return [row.view(now) if row and i + 1 not in links else None for i, row in enumerate(self._eV)]
