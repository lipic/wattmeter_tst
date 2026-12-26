import json
from main.ondemand import load
try:
 from time import ticks_ms, ticks_diff
except ImportError:
 from time import monotonic
 def ticks_ms():
  return int(monotonic() * 1000)
 def ticks_diff(a, b):
  return a - b
_bJ = 4096
class Home:
 def __init__(self, wifi, setting, lan, path='home.json'):
  self.wifi = wifi
  self.setting = setting
  self.lan = lan
  self.path = path
  self.busy = False
  self.reading = False
  self.samples = {}
  self._ck = 0
  self._fH = {}
  self.lost = False
  self._dI = None
  self._eO = False
  self.config = self._fm() if path else None
 def _fm(self):
  _dL = load('home_edit')._dL
  for path in (self.path, self.path + '.bak'):
   try:
    with open(path) as f:
     data = json.load(f)
    if not _dL(data, self.lan.local_ip):
     self._eO = path != self.path
     return data
   except (OSError, ValueError, TypeError):
    pass
  return None
 def _fy(self, meter):
  if meter.get('id') == str(self.setting.config['ID']):
   return True
  return self.wifi.isConnected() and self.wifi.wlan_sta.ifconfig()[0] == meter['ip']
 async def save(self, body):
  return await load('home_edit').save(self, body)
 async def discover(self, query=None):
  return await load('home_edit').discover(self, query)
 async def _dY(self, meters):
  self._dI = ticks_ms()
  self.lost = False
  try:
   found = await self.lan.discover(self.wifi)
  except (OSError, ValueError, MemoryError):
   return
  if meters is not self.config['meters']:
   return
  for peer in found:
   for m in meters:
    if m['id'] == peer['id'] and self._fH.get(m['id'], m['ip']) != peer['ip']:
     self._fH[m['id']] = peer['ip']
     self.samples.pop(m['id'], None)
 async def _dG(self):
  meters = self.config['meters'] if self.config else ()
  if not meters:
   return {'meters': []}
  if not self.reading:
   self.reading = True
   try:
    start = ticks_ms()
    if self.lost and (not self.busy) and (self._dI is None or not 0 <= ticks_diff(start, self._dI) < 60000):
     await self._dY(meters)
    for _ in meters:
     if ticks_diff(ticks_ms(), start) >= 3000 or meters is not self.config['meters']:
      break
     m = meters[self._ck]
     self._ck = (self._ck + 1) % len(meters)
     last = self.samples.get(m['id'])
     if last and 0 <= ticks_diff(ticks_ms(), last[0]) < 5000:
      continue
     w = None
     peer = m
     if m['id'] in self._fH:
      peer = {'id': m['id'], 'ip': self._fH[m['id']]}
     if not self._fy(peer):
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
