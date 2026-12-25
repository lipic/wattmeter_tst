import time
_RETRY_MS = 30000
_BASIC_RECHECK_MS = 300000
_MAX_AGE_MS = 15000
_MAX_PER_CYCLE = 2
def _decode(raw):
 if not isinstance(raw, (bytes, bytearray)) or len(raw) != 20:
  return None
 def word(offset):
  return raw[offset] << 8 | raw[offset + 1]
 fw, pilot, state = (word(0), word(2), word(12))
 if not 0 < fw < 65535 or not 1 <= pilot <= 7 or state > 7:
  return None
 cme, pwm, power = (word(14), word(16), word(18))
 return {'type': 'chargebyte', 'fw': fw, 'protocol': pilot, 'status': word(4), 'state': state, 'cme': cme if cme <= 13 else None, 'pwm': pwm if pwm <= 100 else None, 'offered_w': power * 100 if power != 65535 else None}
async def _read_station(bus, number, vehicle):
 read = getattr(bus, 'readOptional', bus.readEvseRegister)
 sample = _decode(await read(1005, 10, number))
 if sample and sample['protocol'] == 7 and (vehicle in (2, 3, 4)):
  try:
   raw = await read(3000, 23, number)
   if isinstance(raw, (bytes, bytearray)) and len(raw) == 46 and (raw[28:30] == b'\x00\x04') and (raw[44:46] == b'\x00\x00') and (raw[0] == 0) and (raw[1] <= 100):
    sample['soc'] = raw[1]
  except Exception:
   pass
 return sample
class _Station:
 def __init__(self, vehicle):
  self.vehicle = vehicle
  self.ready = False
  self.sample = None
  self.fw = None
  self.at = None
  self.misses = 0
 def due(self, now):
  if not self.ready:
   return False
  if self.fw is not None or self.at is None:
   return True
  delay = _RETRY_MS if self.misses == 1 else _BASIC_RECHECK_MS
  age = time.ticks_diff(now, self.at)
  return age < 0 or age >= delay
 def update(self, sample):
  self.at = time.ticks_ms()
  self.sample = sample
  if sample:
   self.fw = sample['fw']
   self.misses = 0
  else:
   self.misses = min(2, self.misses + 1)
   if self.misses >= 2:
    self.fw = None
 def view(self, now):
  if self.vehicle is None:
   return {'type': 'offline'}
  if self.sample and 0 <= time.ticks_diff(now, self.at) < _MAX_AGE_MS:
   return self.sample
  if self.fw is not None:
   return {'type': 'chargebyte', 'fw': self.fw}
  return {'type': 'basic' if self.misses else 'detecting'}
class WiredStations:
 def __init__(self):
  self._rows = []
  self._next = 0
 def resize(self, count, links):
  del self._rows[count:]
  while len(self._rows) < count:
   self._rows.append(None)
  for i in range(count):
   if i + 1 in links:
    self._rows[i] = None
 def observe(self, number, vehicle):
  row = self._rows[number - 1]
  if row is None or row.vehicle is None or vehicle is None:
   self._rows[number - 1] = _Station(vehicle)
  else:
   row.ready = True
   if row.vehicle != vehicle:
    row.vehicle = vehicle
    row.sample = None
 async def poll(self, interface, setting, revision):
  count = len(self._rows)
  sent = 0
  for _ in range(count):
   i = self._next % count
   self._next = i + 1
   row = self._rows[i]
   if row is None or not row.due(time.ticks_ms()):
    continue
   if setting.revision != revision:
    return
   try:
    lock = getattr(interface, 'lock', None)
    if lock and lock.locked():
     return
    async with interface as bus:
     sample = await _read_station(bus, i + 1, row.vehicle)
   except Exception:
    sample = None
   if setting.revision != revision:
    return
   row.update(sample)
   sent += 1
   if not sample or sent >= _MAX_PER_CYCLE:
    return
 def snapshot(self, links):
  now = time.ticks_ms()
  return [row.view(now) if row and i + 1 not in links else None for i, row in enumerate(self._rows)]
