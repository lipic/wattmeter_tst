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
_ed = ('auto', 'pv', 'ev', 'heat', 'weather', 'motion', 'phases')
_eg = ('pump', 'aircon', 'washer', 'pool', 'socket')
_bE = 4096
def _eW(value, low, high):
 return isinstance(value, str) and low <= len(value) <= high and (value.strip() == value) and (not any((ord(c) < 32 or ord(c) == 127 for c in value)))
def _cq(body, local_ip):
 if not isinstance(body, dict) or len(body) != len(_ed) + 1 or any((type(body.get(k)) is not bool for k in _ed)):
  return 'invalid'
 meters = body.get('meters')
 if not isinstance(meters, list) or len(meters) > 10:
  return 'invalid'
 for i, meter in enumerate(meters):
  if not isinstance(meter, dict) or len(meter) != 4 or (not _eW(meter.get('id'), 4, 22)) or (not _eW(meter.get('name'), 1, 36)) or (meter.get('type') not in _eg) or (not local_ip(meter.get('ip'))):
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
  self._ce = 0
  self._eo = False
  self.config = self._eI() if path else None
 def _eI(self):
  for path in (self.path, self.path + '.bak'):
   try:
    with open(path) as f:
     data = json.load(f)
    if not _cq(data, self.lan.local_ip):
     self._eo = path != self.path
     return data
   except (OSError, ValueError, TypeError):
    pass
  return None
 def _en(self, config):
  tmp, _eo = (self.path + '.tmp', self.path + '.bak')
  with open(tmp, 'w') as f:
   json.dump(config, f)
  try:
   os.remove(self.path if self._eo or self.config is None else _eo)
  except OSError as e:
   if e.args[0] != 2:
    raise
  if not self._eo and self.config is not None:
   os.rename(self.path, _eo)
   self._eo = True
  os.rename(tmp, self.path)
  self._eo = False
 def _eT(self, meter):
  if meter.get('id') == str(self.setting.config['ID']):
   return True
  return self.wifi.isConnected() and self.wifi.wlan_sta.ifconfig()[0] == meter['ip']
 async def save(self, body):
  error = _cq(body, self.lan.local_ip)
  if error or self.busy:
   return {'error': error or 'busy'}
  self.busy = True
  try:
   old = self.config['meters'] if self.config else ()
   for meter in body['meters']:
    if self._eT(meter):
     return {'error': 'self'}
    if any((m['id'] == meter['id'] and m['ip'] == meter['ip'] for m in old)):
     continue
    try:
     peer = await self.lan._dm(self.wifi, meter['ip'])
    except ValueError:
     return {'error': 'invalid'}
    except OSError:
     return {'error': 'offline'}
    if self._eT(peer):
     return {'error': 'self'}
    if peer['id'] != meter['id'] or peer['ip'] != meter['ip']:
     return {'error': 'offline'}
   if body != self.config:
    if self.path:
     try:
      self._en(body)
     except OSError:
      return {'error': 'storage'}
    self.config = body
    if old != body['meters']:
     self.samples = {}
     self._ce = 0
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
    return {'meters': [m for m in rows if not self._eT(m)]}
   ip = query.get('ip')
   if len(query) != 1 or not self.lan.local_ip(ip):
    return {'meters': [], 'error': 'invalid'}
   if self._eT(query):
    return {'meters': [], 'error': 'self'}
   meter = await self.lan._dm(self.wifi, ip)
   if self._eT(meter):
    return {'meters': [], 'error': 'self'}
   meter['w'] = await self.lan.measure(self.wifi, meter)
   return {'meters': [meter]}
  except ValueError:
   return {'meters': [], 'error': 'invalid'}
  except OSError:
   return {'meters': [], 'error': 'offline'}
  finally:
   self.busy = False
 async def _dv(self):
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
     m = meters[self._ce]
     self._ce = (self._ce + 1) % len(meters)
     last = self.samples.get(m['id'])
     if last and 0 <= ticks_diff(ticks_ms(), last[0]) < 5000:
      continue
     w = None
     if not self._eT(m):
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
