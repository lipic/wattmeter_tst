import time
def _dV(raw):
 if not isinstance(raw, (bytes, bytearray)) or len(raw) != 20:
  return None
 def word(offset):
  return raw[offset] << 8 | raw[offset + 1]
 fw, _fE, state = (word(0), word(2), word(12))
 if not 0 < fw < 65535 or not 1 <= _fE <= 7 or state > 7:
  return None
 cme, pwm, power = (word(14), word(16), word(18))
 return {'type': 'chargebyte', 'fw': fw, 'protocol': _fE, 'status': word(4), 'state': state, 'cme': cme if cme <= 13 else None, 'pwm': pwm if pwm <= 100 else None, 'offered_w': power * 100 if power != 65535 else None}
async def _az(bus, number, _eq):
 read = getattr(bus, 'readOptional', bus.readEvseRegister)
 sample = _dV(await read(1005, 10, number))
 if sample and sample['protocol'] == 7 and (_eq in (2, 3, 4)):
  try:
   raw = await read(3000, 23, number)
   if isinstance(raw, (bytes, bytearray)) and len(raw) == 46 and (raw[28:30] == b'\x00\x04') and (raw[44:46] == b'\x00\x00') and (raw[0] == 0) and (raw[1] <= 100):
    sample['soc'] = raw[1]
  except Exception:
   pass
 return sample
class _di:
 def __init__(self, _eq):
  self._eq = _eq
  self.ready = False
  self.sample = None
  self.fw = None
  self.at = None
  self._eS = 0
 def due(self, now):
  if not self.ready:
   return False
  if self.fw is not None or self.at is None:
   return True
  delay = 30000 if self._eS == 1 else 300000
  age = time.ticks_diff(now, self.at)
  return age < 0 or age >= delay
 def update(self, sample):
  self.at = time.ticks_ms()
  self.sample = sample
  if sample:
   self.fw = sample['fw']
   self._eS = 0
  else:
   self._eS = min(2, self._eS + 1)
   if self._eS >= 2:
    self.fw = None
 def view(self, now):
  if self._eq is None:
   return {'type': 'offline'}
  if self.sample and 0 <= time.ticks_diff(now, self.at) < 15000:
   return self.sample
  if self.fw is not None:
   return {'type': 'chargebyte', 'fw': self.fw}
  return {'type': 'basic' if self._eS else 'detecting'}
class _au:
 def __init__(self):
  self._fp = []
  self._fm = 0
 def resize(self, count, links):
  del self._fp[count:]
  while len(self._fp) < count:
   self._fp.append(None)
  for i in range(count):
   if i + 1 in links:
    self._fp[i] = None
 def _ek(self, number, _eq):
  row = self._fp[number - 1]
  if row is None or row._eq is None or _eq is None:
   self._fp[number - 1] = _di(_eq)
  else:
   row.ready = True
   if row._eq != _eq:
    row._eq = _eq
    row.sample = None
 async def poll(self, interface, setting, _dJ):
  count = len(self._fp)
  sent = 0
  for _ in range(count):
   i = self._fm % count
   self._fm = i + 1
   row = self._fp[i]
   if row is None or not row.due(time.ticks_ms()):
    continue
   if setting._dJ != _dJ:
    return
   try:
    lock = getattr(interface, 'lock', None)
    if lock and lock.locked():
     return
    async with interface as bus:
     sample = await _az(bus, i + 1, row._eq)
   except Exception:
    sample = None
   if setting._dJ != _dJ:
    return
   row.update(sample)
   sent += 1
   if not sample or sent >= 2:
    return
 def snapshot(self, links):
  now = time.ticks_ms()
  return [row.view(now) if row and i + 1 not in links else None for i, row in enumerate(self._fp)]
