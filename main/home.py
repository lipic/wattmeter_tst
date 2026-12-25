import json
import os
try:
 from time import ticks_ms, ticks_diff
except ImportError:
 from time import monotonic
 def ticks_ms():
  return int(monotonic() * 1000)
 def ticks_diff(a, b):
  return a - b
_dW = ('auto', 'pv', 'ev', 'heat', 'weather', 'motion', 'phases')
_dZ = ('pump', 'aircon', 'washer', 'pool', 'socket')
_bE = 4096
def _eL(value, low, high):
 return isinstance(value, str) and low <= len(value) <= high and (value.strip() == value) and (not any((ord(c) < 32 or ord(c) == 127 for c in value)))
def _cn(body, local_ip):
 if not isinstance(body, dict) or len(body) != len(_dW) + 1 or any((type(body.get(k)) is not bool for k in _dW)):
  return 'invalid'
 meters = body.get('meters')
 if not isinstance(meters, list) or len(meters) > 10:
  return 'invalid'
 for i, meter in enumerate(meters):
  if not isinstance(meter, dict) or len(meter) != 4 or (not _eL(meter.get('id'), 4, 22)) or (not _eL(meter.get('name'), 1, 36)) or (meter.get('type') not in _dZ) or (not local_ip(meter.get('ip'))):
   return 'invalid'
  for j in range(i):
   if meters[j]['ip'] == meter['ip'] or meters[j]['id'] == meter['id']:
    return 'duplicate'
 return None
class Home:
 def __init__(self, wifi, setting, lan, path='home.json'):
  self.wifi = wifi
  self.setting = setting
  self.lan = lan
  self.path = path
  self.busy = False
  self.reading = False
  self.samples = {}
  self._cb = 0
  self._eg = False
  self.config = self._ey() if path else None
 def _ey(self):
  for path in (self.path, self.path + '.bak'):
   try:
    with open(path) as f:
     data = json.load(f)
    if not _cn(data, self.lan.local_ip):
     self._eg = path != self.path
     return data
   except (OSError, ValueError, TypeError):
    pass
  return None
 def _ef(self, config):
  tmp, _eg = (self.path + '.tmp', self.path + '.bak')
  with open(tmp, 'w') as f:
   json.dump(config, f)
  try:
   os.remove(self.path if self._eg or self.config is None else _eg)
  except OSError as e:
   if e.args[0] != 2:
    raise
  if not self._eg and self.config is not None:
   os.rename(self.path, _eg)
   self._eg = True
  os.rename(tmp, self.path)
  self._eg = False
 def _eI(self, meter):
  if meter.get('id') == str(self.setting.config['ID']):
   return True
  return self.wifi.isConnected() and self.wifi.wlan_sta.ifconfig()[0] == meter['ip']
 async def save(self, body):
  error = _cn(body, self.lan.local_ip)
  if error or self.busy:
   return {'error': error or 'busy'}
  self.busy = True
  try:
   old = self.config['meters'] if self.config else ()
   for meter in body['meters']:
    if self._eI(meter):
     return {'error': 'self'}
    if any((m['id'] == meter['id'] and m['ip'] == meter['ip'] for m in old)):
     continue
    try:
     peer = await self.lan._dh(self.wifi, meter['ip'])
    except ValueError:
     return {'error': 'invalid'}
    except OSError:
     return {'error': 'offline'}
    if self._eI(peer):
     return {'error': 'self'}
    if peer['id'] != meter['id'] or peer['ip'] != meter['ip']:
     return {'error': 'offline'}
   if body != self.config:
    if self.path:
     try:
      self._ef(body)
     except OSError:
      return {'error': 'storage'}
    self.config = body
    if old != body['meters']:
     self.samples = {}
     self._cb = 0
   return {'config': self.config}
  finally:
   self.busy = False
 async def discover(self, query=None):
  if self.busy:
   return {'meters': [], 'error': 'busy'}
  self.busy = True
  try:
   if query is None:
    rows = await self.lan.discover(self.wifi)
    return {'meters': [m for m in rows if not self._eI(m)]}
   ip = query.get('ip')
   if len(query) != 1 or not self.lan.local_ip(ip):
    return {'meters': [], 'error': 'invalid'}
   if self._eI(query):
    return {'meters': [], 'error': 'self'}
   meter = await self.lan._dh(self.wifi, ip)
   if self._eI(meter):
    return {'meters': [], 'error': 'self'}
   meter['w'] = await self.lan.measure(self.wifi, meter)
   return {'meters': [meter]}
  except ValueError:
   return {'meters': [], 'error': 'invalid'}
  except OSError:
   return {'meters': [], 'error': 'offline'}
  finally:
   self.busy = False
 async def _dq(self):
  meters = self.config['meters'] if self.config else ()
  if not meters:
   return {'meters': []}
  if not self.reading:
   self.reading = True
   try:
    start = ticks_ms()
    for _ in meters:
     if ticks_diff(ticks_ms(), start) >= 3000:
      break
     m = meters[self._cb]
     self._cb = (self._cb + 1) % len(meters)
     last = self.samples.get(m['id'])
     if last and 0 <= ticks_diff(ticks_ms(), last[0]) < 5000:
      continue
     w = None
     if not self._eI(m):
      w = await self.lan.measure(self.wifi, m)
     if meters is not self.config['meters']:
      break
     self.samples[m['id']] = (ticks_ms(), w)
   finally:
    self.reading = False
  rows = []
  for m in self.config['meters']:
   last = self.samples.get(m['id'])
   w = last[1] if last and 0 <= ticks_diff(ticks_ms(), last[0]) < 15000 else None
   rows.append({'id': m['id'], 'ip': m['ip'], 'w': w})
  return {'meters': rows}
