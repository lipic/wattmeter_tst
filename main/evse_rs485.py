import time
def _dX(raw):
 if not isinstance(raw, (bytes, bytearray)) or len(raw) != 20:
  return None
 def word(offset):
  return raw[offset] << 8 | raw[offset + 1]
 fw, _fH, state = (word(0), word(2), word(12))
 if not 0 < fw < 65535 or not 1 <= _fH <= 7 or state > 7:
  return None
 cme, pwm, power = (word(14), word(16), word(18))
 return {'type': 'chargebyte', 'fw': fw, 'protocol': _fH, 'status': word(4), 'state': state, 'cme': cme if cme <= 13 else None, 'pwm': pwm if pwm <= 100 else None, 'offered_w': power * 100 if power != 65535 else None}
async def _az(bus, number, _es):
 read = getattr(bus, 'readOptional', bus.readEvseRegister)
 sample = _dX(await read(1005, 10, number))
 if sample and sample['protocol'] == 7 and (_es in (2, 3, 4)):
  try:
   raw = await read(3000, 23, number)
   if isinstance(raw, (bytes, bytearray)) and len(raw) == 46 and (raw[28:30] == b'\x00\x04') and (raw[44:46] == b'\x00\x00') and (raw[0] == 0) and (raw[1] <= 100):
    sample['soc'] = raw[1]
  except Exception:
   pass
 return sample
class _di:
 def __init__(self, _es):
  self._es = _es
  self.ready = False
  self.sample = None
  self.fw = None
  self.at = None
  self._eU = 0
 def due(self, now):
  if not self.ready:
   return False
  if self.fw is not None or self.at is None:
   return True
  delay = 30000 if self._eU == 1 else 300000
  age = time.ticks_diff(now, self.at)
  return age < 0 or age >= delay
 def update(self, sample):
  self.at = time.ticks_ms()
  self.sample = sample
  if sample:
   self.fw = sample['fw']
   self._eU = 0
  else:
   self._eU = min(2, self._eU + 1)
   if self._eU >= 2:
    self.fw = None
 def view(self, now):
  if self._es is None:
   return {'type': 'offline'}
  if self.sample and 0 <= time.ticks_diff(now, self.at) < 15000:
   return self.sample
  if self.fw is not None:
   return {'type': 'chargebyte', 'fw': self.fw}
  return {'type': 'basic' if self._eU else 'detecting'}
class _au:
 def __init__(self):
  self._fr = []
  self._fo = 0
 def resize(self, count, links):
  del self._fr[count:]
  while len(self._fr) < count:
   self._fr.append(None)
  for i in range(count):
   if i + 1 in links:
    self._fr[i] = None
 def _em(self, number, _es):
  row = self._fr[number - 1]
  if row is None or row._es is None or _es is None:
   self._fr[number - 1] = _di(_es)
  else:
   row.ready = True
   if row._es != _es:
    row._es = _es
    row.sample = None
 async def poll(self, interface, setting, _dL):
  count = len(self._fr)
  sent = 0
  for _ in range(count):
   i = self._fo % count
   self._fo = i + 1
   row = self._fr[i]
   if row is None or not row.due(time.ticks_ms()):
    continue
   if setting._dL != _dL:
    return
   try:
    lock = getattr(interface, 'lock', None)
    if lock and lock.locked():
     return
    async with interface as bus:
     sample = await _az(bus, i + 1, row._es)
   except Exception:
    sample = None
   if setting._dL != _dL:
    return
   row.update(sample)
   sent += 1
   if not sample or sent >= 2:
    return
 def snapshot(self, links):
  now = time.ticks_ms()
  return [row.view(now) if row and i + 1 not in links else None for i, row in enumerate(self._fr)]
