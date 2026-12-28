import time
def _dX(raw):
 if not isinstance(raw, (bytes, bytearray)) or len(raw) != 20:
  return None
 def word(offset):
  return raw[offset] << 8 | raw[offset + 1]
 fw, _fL, state = (word(0), word(2), word(12))
 if not 0 < fw < 65535 or not 1 <= _fL <= 7 or state > 7:
  return None
 cme, pwm, power = (word(14), word(16), word(18))
 return {'type': 'chargebyte', 'fw': fw, 'protocol': _fL, 'status': word(4), 'state': state, 'cme': cme if cme <= 13 else None, 'pwm': pwm if pwm <= 100 else None, 'offered_w': power * 100 if power != 65535 else None}
async def _ax(bus, number, _eu):
 read = getattr(bus, 'readOptional', bus.readEvseRegister)
 sample = _dX(await read(1005, 10, number))
 if sample and sample['protocol'] == 7 and (_eu in (2, 3, 4)):
  try:
   raw = await read(3000, 23, number)
   if isinstance(raw, (bytes, bytearray)) and len(raw) == 46 and (raw[28:30] == b'\x00\x04') and (raw[44:46] == b'\x00\x00') and (raw[0] == 0) and (raw[1] <= 100):
    sample['soc'] = raw[1]
  except Exception:
   pass
 return sample
class _df:
 def __init__(self, _eu):
  self._eu = _eu
  self.ready = False
  self.sample = None
  self.fw = None
  self.at = None
  self._eX = 0
 def due(self, now):
  if not self.ready:
   return False
  if self.fw is not None or self.at is None:
   return True
  delay = 30000 if self._eX == 1 else 300000
  age = time.ticks_diff(now, self.at)
  return age < 0 or age >= delay
 def update(self, sample):
  self.at = time.ticks_ms()
  self.sample = sample
  if sample:
   self.fw = sample['fw']
   self._eX = 0
  else:
   self._eX = min(2, self._eX + 1)
   if self._eX >= 2:
    self.fw = None
 def view(self, now):
  if self._eu is None:
   return {'type': 'offline'}
  if self.sample and 0 <= time.ticks_diff(now, self.at) < 15000:
   return self.sample
  if self.fw is not None:
   return {'type': 'chargebyte', 'fw': self.fw}
  return {'type': 'basic' if self._eX else 'detecting'}
class _as:
 def __init__(self):
  self._fx = []
  self._fs = 0
 def resize(self, count, links):
  del self._fx[count:]
  while len(self._fx) < count:
   self._fx.append(None)
  for i in range(count):
   if i + 1 in links:
    self._fx[i] = None
 def _eo(self, number, _eu):
  row = self._fx[number - 1]
  if row is None or row._eu is None or _eu is None:
   self._fx[number - 1] = _df(_eu)
  else:
   row.ready = True
   if row._eu != _eu:
    row._eu = _eu
    row.sample = None
 async def poll(self, interface, setting, _dI):
  count = len(self._fx)
  sent = 0
  for _ in range(count):
   i = self._fs % count
   self._fs = i + 1
   row = self._fx[i]
   if row is None or not row.due(time.ticks_ms()):
    continue
   if setting._dI != _dI:
    return
   try:
    lock = getattr(interface, 'lock', None)
    if lock and lock.locked():
     return
    async with interface as bus:
     sample = await _ax(bus, i + 1, row._eu)
   except Exception:
    sample = None
   if setting._dI != _dI:
    return
   row.update(sample)
   sent += 1
   if not sample or sent >= 2:
    return
 def snapshot(self, links):
  now = time.ticks_ms()
  return [row.view(now) if row and i + 1 not in links else None for i, row in enumerate(self._fx)]
