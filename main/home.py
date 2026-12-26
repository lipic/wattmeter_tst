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
_et = ('auto', 'pv', 'ev', 'heat', 'weather', 'motion', 'phases')
_ew = ('pump', 'aircon', 'washer', 'pool', 'socket')
_bL = 4096
def _fr(value, low, high):
 return isinstance(value, str) and low <= len(value) <= high and (value.strip() == value) and (not any((ord(c) < 32 or ord(c) == 127 for c in value)))
def _cB(body, local_ip):
 if not isinstance(body, dict) or len(body) != len(_et) + 1 or any((type(body.get(k)) is not bool for k in _et)):
  return 'invalid'
 meters = body.get('meters')
 if not isinstance(meters, list) or len(meters) > 10:
  return 'invalid'
 for i, meter in enumerate(meters):
  if not isinstance(meter, dict) or len(meter) != 4 or (not _fr(meter.get('id'), 4, 22)) or (not _fr(meter.get('name'), 1, 36)) or (meter.get('type') not in _ew) or (not local_ip(meter.get('ip'))):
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
  self._cn = 0
  self._fx = {}
  self.lost = False
  self._dJ = None
  self._eI = False
  self.config = self._fd() if path else None
 def _fd(self):
  for path in (self.path, self.path + '.bak'):
   try:
    with open(path) as f:
     data = json.load(f)
    if not _cB(data, self.lan.local_ip):
     self._eI = path != self.path
     return data
   except (OSError, ValueError, TypeError):
    pass
  return None
 def _eH(self, config):
  tmp, _eI = (self.path + '.tmp', self.path + '.bak')
  with open(tmp, 'w') as f:
   json.dump(config, f)
  try:
   os.remove(self.path if self._eI or self.config is None else _eI)
  except OSError as e:
   if e.args[0] != 2:
    raise
  if not self._eI and self.config is not None:
   os.rename(self.path, _eI)
   self._eI = True
  os.rename(tmp, self.path)
  self._eI = False
 def _fo(self, meter):
  if meter.get('id') == str(self.setting.config['ID']):
   return True
  return self.wifi.isConnected() and self.wifi.wlan_sta.ifconfig()[0] == meter['ip']
 async def save(self, body):
  error = _cB(body, self.lan.local_ip)
  if error or self.busy:
   return {'error': error or 'busy'}
  self.busy = True
  try:
   old = self.config['meters'] if self.config else ()
   for meter in body['meters']:
    if self._fo(meter):
     return {'error': 'self'}
    if any((m['id'] == meter['id'] and m['ip'] == meter['ip'] for m in old)):
     continue
    try:
     peer = await self.lan._dy(self.wifi, meter['ip'])
    except ValueError:
     return {'error': 'invalid'}
    except OSError:
     return {'error': 'offline'}
    if self._fo(peer):
     return {'error': 'self'}
    if peer['id'] != meter['id'] or peer['ip'] != meter['ip']:
     return {'error': 'offline'}
   if body != self.config:
    if self.path:
     try:
      self._eH(body)
     except OSError:
      return {'error': 'storage'}
    self.config = body
    if old != body['meters']:
     self.samples = {}
     self._cn = 0
     self._fx = {}
     self.lost = False
     self._dJ = None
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
    return {'meters': [m for m in rows if not self._fo(m)]}
   ip = query.get('ip')
   if len(query) != 1 or not self.lan.local_ip(ip):
    return {'meters': [], 'error': 'invalid'}
   if self._fo(query):
    return {'meters': [], 'error': 'self'}
   meter = await self.lan._dy(self.wifi, ip)
   if self._fo(meter):
    return {'meters': [], 'error': 'self'}
   meter['w'] = await self.lan.measure(self.wifi, meter)
   return {'meters': [meter]}
  except ValueError:
   return {'meters': [], 'error': 'invalid'}
  except OSError:
   return {'meters': [], 'error': 'offline'}
  finally:
   self.busy = False
 async def _dV(self, meters):
  self._dJ = ticks_ms()
  self.lost = False
  try:
   found = await self.lan.discover(self.wifi)
  except (OSError, ValueError, MemoryError):
   return
  if meters is not self.config['meters']:
   return
  for peer in found:
   for m in meters:
    if m['id'] == peer['id'] and self._fx.get(m['id'], m['ip']) != peer['ip']:
     self._fx[m['id']] = peer['ip']
     self.samples.pop(m['id'], None)
 async def _dH(self):
  meters = self.config['meters'] if self.config else ()
  if not meters:
   return {'meters': []}
  if not self.reading:
   self.reading = True
   try:
    start = ticks_ms()
    if self.lost and (not self.busy) and (self._dJ is None or not 0 <= ticks_diff(start, self._dJ) < 60000):
     await self._dV(meters)
    for _ in meters:
     if ticks_diff(ticks_ms(), start) >= 3000 or meters is not self.config['meters']:
      break
     m = meters[self._cn]
     self._cn = (self._cn + 1) % len(meters)
     last = self.samples.get(m['id'])
     if last and 0 <= ticks_diff(ticks_ms(), last[0]) < 5000:
      continue
     w = None
     peer = m
     if m['id'] in self._fx:
      peer = {'id': m['id'], 'ip': self._fx[m['id']]}
     if not self._fo(peer):
      w = await self.lan.measure(self.wifi, peer)
     if meters is not self.config['meters']:
      break
     if w is None:
      self.lost = True
     self.samples[m['id']] = (ticks_ms(), w)
   finally:
    self.reading = False
  rows = []
  for m in self.config['meters']:
   last = self.samples.get(m['id'])
   w = last[1] if last and 0 <= ticks_diff(ticks_ms(), last[0]) < 15000 else None
   rows.append({'id': m['id'], 'ip': m['ip'], 'w': w})
  return {'meters': rows}
