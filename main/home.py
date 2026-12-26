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
_ev = ('auto', 'pv', 'ev', 'heat', 'weather', 'motion', 'phases')
_ey = ('pump', 'aircon', 'washer', 'pool', 'socket')
_bL = 4096
def _fv(value, low, high):
 return isinstance(value, str) and low <= len(value) <= high and (value.strip() == value) and (not any((ord(c) < 32 or ord(c) == 127 for c in value)))
def _cB(body, local_ip):
 if not isinstance(body, dict) or len(body) != len(_ev) + 1 or any((type(body.get(k)) is not bool for k in _ev)):
  return 'invalid'
 meters = body.get('meters')
 if not isinstance(meters, list) or len(meters) > 10:
  return 'invalid'
 for i, meter in enumerate(meters):
  if not isinstance(meter, dict) or len(meter) != 4 or (not _fv(meter.get('id'), 4, 22)) or (not _fv(meter.get('name'), 1, 36)) or (meter.get('type') not in _ey) or (not local_ip(meter.get('ip'))):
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
  self._cm = 0
  self._fB = {}
  self.lost = False
  self._dK = None
  self._eL = False
  self.config = self._fh() if path else None
 def _fh(self):
  for path in (self.path, self.path + '.bak'):
   try:
    with open(path) as f:
     data = json.load(f)
    if not _cB(data, self.lan.local_ip):
     self._eL = path != self.path
     return data
   except (OSError, ValueError, TypeError):
    pass
  return None
 def _eK(self, config):
  tmp, _eL = (self.path + '.tmp', self.path + '.bak')
  with open(tmp, 'w') as f:
   json.dump(config, f)
  try:
   os.remove(self.path if self._eL or self.config is None else _eL)
  except OSError as e:
   if e.args[0] != 2:
    raise
  if not self._eL and self.config is not None:
   os.rename(self.path, _eL)
   self._eL = True
  os.rename(tmp, self.path)
  self._eL = False
 def _fs(self, meter):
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
    if self._fs(meter):
     return {'error': 'self'}
    if any((m['id'] == meter['id'] and m['ip'] == meter['ip'] for m in old)):
     continue
    try:
     peer = await self.lan._dz(self.wifi, meter['ip'])
    except ValueError:
     return {'error': 'invalid'}
    except OSError:
     return {'error': 'offline'}
    if self._fs(peer):
     return {'error': 'self'}
    if peer['id'] != meter['id'] or peer['ip'] != meter['ip']:
     return {'error': 'offline'}
   if body != self.config:
    if self.path:
     try:
      self._eK(body)
     except OSError:
      return {'error': 'storage'}
    self.config = body
    if old != body['meters']:
     self.samples = {}
     self._cm = 0
     self._fB = {}
     self.lost = False
     self._dK = None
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
    return {'meters': [m for m in rows if not self._fs(m)]}
   ip = query.get('ip')
   if len(query) != 1 or not self.lan.local_ip(ip):
    return {'meters': [], 'error': 'invalid'}
   if self._fs(query):
    return {'meters': [], 'error': 'self'}
   meter = await self.lan._dz(self.wifi, ip)
   if self._fs(meter):
    return {'meters': [], 'error': 'self'}
   meter['w'] = await self.lan.measure(self.wifi, meter)
   return {'meters': [meter]}
  except ValueError:
   return {'meters': [], 'error': 'invalid'}
  except OSError:
   return {'meters': [], 'error': 'offline'}
  finally:
   self.busy = False
 async def _dW(self, meters):
  self._dK = ticks_ms()
  self.lost = False
  try:
   found = await self.lan.discover(self.wifi)
  except (OSError, ValueError, MemoryError):
   return
  if meters is not self.config['meters']:
   return
  for peer in found:
   for m in meters:
    if m['id'] == peer['id'] and self._fB.get(m['id'], m['ip']) != peer['ip']:
     self._fB[m['id']] = peer['ip']
     self.samples.pop(m['id'], None)
 async def _dI(self):
  meters = self.config['meters'] if self.config else ()
  if not meters:
   return {'meters': []}
  if not self.reading:
   self.reading = True
   try:
    start = ticks_ms()
    if self.lost and (not self.busy) and (self._dK is None or not 0 <= ticks_diff(start, self._dK) < 60000):
     await self._dW(meters)
    for _ in meters:
     if ticks_diff(ticks_ms(), start) >= 3000 or meters is not self.config['meters']:
      break
     m = meters[self._cm]
     self._cm = (self._cm + 1) % len(meters)
     last = self.samples.get(m['id'])
     if last and 0 <= ticks_diff(ticks_ms(), last[0]) < 5000:
      continue
     w = None
     peer = m
     if m['id'] in self._fB:
      peer = {'id': m['id'], 'ip': self._fB[m['id']]}
     if not self._fs(peer):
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
