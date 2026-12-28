import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _cZ, _aK
 from main.ondemand import load
else:
 import asyncio
 from .evse_auth import Client, _cZ, _aK
 from .ondemand import load
def _now():
 if hasattr(time, 'ticks_ms'):
  return time.ticks_ms()
 return int(time.monotonic() * 1000)
def _age(start):
 if hasattr(time, 'ticks_diff'):
  return time.ticks_diff(time.ticks_ms(), start)
 return _now() - start
def _dh(ip):
 if not isinstance(ip, str) or not 7 <= len(ip) <= 15:
  raise ValueError()
 parts = ip.split('.')
 if len(parts) != 4:
  raise ValueError()
 value = 0
 for part in parts:
  n = int(part)
  if str(n) != part or not 0 <= n <= 255:
   raise ValueError()
  value = value << 8 | n
 return value
def _eK(ip, net):
 own, mask = net
 addr, host, bits = (_dh(ip), _dh(own), _dh(mask))
 _fa = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _fa < host < _fa + hosts) or (not _fa < addr < _fa + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _fr(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _dr(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _eK(ip, net), 'name': _fr(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _fl(ip, command):
 data = b'' if command is None else json.dumps(command).encode()
 verb = 'GET /meterInfo' if command is None else 'POST /meterControl'
 header = '{} HTTP/1.0\r\nHost: {}:8000\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n'
 reader, writer = await asyncio.open_connection(ip, 8000)
 try:
  writer.write(header.format(verb, ip, len(data)).encode() + data)
  await writer.drain()
  line = await reader.readline()
  if not line.startswith((b'HTTP/1.0 200 ', b'HTTP/1.1 200 ')):
   raise OSError()
  size, total = (0, len(line))
  while line != b'\r\n':
   line = await reader.readline()
   total += len(line)
   if not line.endswith(b'\r\n') or total > 960:
    raise OSError()
   if line.lower().startswith(b'content-length:'):
    size = int(line.split(b':', 1)[1].strip())
  if not 0 < size <= 512:
   raise OSError()
  return json.loads(await reader.readexactly(size))
 finally:
  writer.close()
  await writer.wait_closed()
async def _fi(ip, command=None, ms=1000):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_fl(ip, command), ms)
 return await asyncio.wait_for(_fl(ip, command), ms / 1000)
def _dm(step):
 pass
def _eJ(code):
 return {'process': False, 'error': code}
class _aM:
 _dA = _cZ
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._eb = False
  self._fy = None
  self._do = False
  self._cx = None
  self._results = []
  self._cA = {}
  self._fo = set()
  self._ea = {}
  self._fj = None
  self._dq = _now()
  self._dn = {}
  self.mark = _dm
  self.modes = {}
 def _dl(self):
  if not self.wifi.isConnected():
   raise OSError()
  return self.wifi.wlan_sta.ifconfig()[:2]
 def _ip(self, link):
  return self._cA.get(link.get('uid'), link.get('ip', ''))
 def config(self):
  rows = []
  for i in range(1, 11):
   link = self.setting.links.get(i)
   row = {'mode': 'rs485', 'amps': int(self.setting.config['inp,EVSE' + str(i)]), 'uid': '', 'name': '', 'ip': '', 'paired': False}
   if link is not None:
    row.update({'mode': 'wifi', 'uid': link.get('uid', ''), 'name': link.get('name', ''), 'ip': self._ip(link), 'paired': bool(link.get('key'))})
   rows.append(row)
  return {'count': int(self.setting.config['in,EVSE-NUMBER']), 'stations': rows}
 async def search(self, manual=None):
  if manual is not None:
   if self._do:
    return {'stations': [], 'error': 'busy'}
   self._do = True
   try:
    return await self._discover(manual)
   finally:
    self._do = False
  if self._fy is not None:
   done, result = self._fy
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._fy = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._fy = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._dl()
   if manual is not None:
    ip = _eK(manual.get('ip'), net)
    try:
     info = _dr(await _fi(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   discover = load('evse_discovery').discover
   self.mark(b'find')
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_dr(item, item['ip'], net))
    except (KeyError, ValueError):
     pass
   self._results = found
   self._cx = _now()
   return {'stations': found}
  except ValueError:
   return {'stations': [], 'error': 'invalid'}
  except Exception:
   return {'stations': [], 'error': 'offline'}
 async def save(self, body):
  if self._eb:
   return _eJ('busy')
  self._eb = True
  try:
   return await load('evse_pair').save(self, body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _eJ('invalid')
  except OSError:
   return _eJ('offline')
  finally:
   self._eb = False
 def holding(self):
  if self._fj is not None:
   if 0 <= _age(self._fj) < _cZ + _aK:
    return True
   self._fj = None
  return False
 def _eM(self, uid):
  return self._ea.get(uid, (0, 0))[0] >= 5
 async def _read(self, i, link):
  net = self._dl()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._fo and self._cx is not None and (0 <= _age(self._cx) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _eK(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  try:
   reply = await _fi(ip, body)
  except (OSError, asyncio.TimeoutError):
   if not 0 <= _age(self._dq) < 1100 or self._eM(uid):
    raise
   body = client.request()
   started = _now()
   reply = await _fi(ip, body)
  nonce, state = client.verify(body, reply)
  self._cA[uid] = ip
  online, configured, _ep, _eu = state
  if not online or _eu not in (1, 2, 3, 4):
   return None
  self._dn[i] = (started, ip, client, nonce)
  if client.mode:
   self.modes[i] = client.mode
  return (configured, _ep, 3 if _eu == 4 else _eu)
 async def _eO(self, i, limit):
  amps, source, free = limit
  started, ip, client, nonce = self._dn.pop(i)
  if not 0 <= _age(started) < _aK:
   return None
  _eK(ip, self._dl())
  body = client.request(amps, nonce, source, free)
  _, state = client.verify(body, await _fi(ip, body, 1500))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._dv else True
 async def _eI(self, jobs, action, _dI):
  todo = list(jobs)
  results = {}
  start = self._dq = _now()
  async def _fb():
   while todo and 0 <= _age(start) < 1100 and (_dI == self.setting._dI):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(_fb() for _ in range(min(3, len(todo)))))
  else:
   await _fb()
  return results
 async def _dG(self, jobs, _dI):
  self._dn = {}
  self.modes = {}
  now = _now()
  turn = {}
  for i, link in jobs.items():
   uid = link.get('uid')
   if not self._eM(uid) or not 0 <= _age(self._ea[uid][1]) < 5000:
    turn[i] = link
  self.mark(b'st-read')
  result = await self._eI(turn, self._read, _dI)
  _eX = {}
  for i, link in jobs.items():
   uid = link.get('uid')
   if i not in result:
    if uid in self._ea:
     _eX[uid] = self._ea[uid]
   elif result[i] is None:
    _eX[uid] = (min(5, self._ea.get(uid, (0, 0))[0] + 1), now)
  self._ea = _eX
  self._fo = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._fo:
   if self._fy is None and (self._cx is None or not 0 <= _age(self._cx) < 15000):
    self._results = []
    self._cx = _now()
    asyncio.create_task(self.search())
  return result
 async def _cY(self, _dt, _dI):
  self.mark(b'st-write')
  return await self._eI(_dt, self._eO, _dI)
