import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _dc, _aL
else:
 import asyncio
 from .evse_auth import Client, _dc, _aL
def _now():
 if hasattr(time, 'ticks_ms'):
  return time.ticks_ms()
 return int(time.monotonic() * 1000)
def _age(start):
 if hasattr(time, 'ticks_diff'):
  return time.ticks_diff(time.ticks_ms(), start)
 return _now() - start
def _dk(ip):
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
def _eL(ip, net):
 own, mask = net
 addr, host, bits = (_dk(ip), _dk(own), _dk(mask))
 _fa = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _fa < host < _fa + hosts) or (not _fa < addr < _fa + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _fq(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _du(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _eL(ip, net), 'name': _fq(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _fk(ip, command):
 data = b'' if command is None else json.dumps(command).encode()
 verb = 'GET /meterInfo' if command is None else 'POST /meterControl'
 header = '{} HTTP/1.0\r\nHost: {}:8000\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n'
 reader, writer = await asyncio.open_connection(ip, 8000)
 try:
  writer.write(header.format(verb, ip, len(data)).encode() + data)
  await writer.drain()
  raw = b''
  while b'\r\n\r\n' not in raw:
   chunk = await reader.read(192)
   if not chunk or len(raw) >= 768:
    raise OSError()
   raw += chunk
  headers, body = raw.split(b'\r\n\r\n', 1)
  lines = headers.split(b'\r\n')
  if not lines[0].startswith((b'HTTP/1.0 200 ', b'HTTP/1.1 200 ')):
   raise OSError()
  size = 0
  for line in lines[1:]:
   if line.lower().startswith(b'content-length:'):
    size = int(line.split(b':', 1)[1].strip())
  if not 0 < size <= 512 or len(body) > size:
   raise OSError()
  if len(body) < size:
   body += await reader.readexactly(size - len(body))
  return json.loads(body.decode())
 finally:
  writer.close()
  await writer.wait_closed()
async def _fh(ip, command=None, ms=1000):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_fk(ip, command), ms)
 return await asyncio.wait_for(_fk(ip, command), ms / 1000)
def _do(step):
 pass
def _eK(code):
 return {'process': False, 'error': code}
class _aN:
 _dD = _dc
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._ed = False
  self._fx = None
  self._dr = False
  self._cy = None
  self._results = []
  self._cC = {}
  self._fn = set()
  self._ec = {}
  self._fi = None
  self._dt = _now()
  self._dp = {}
  self.mark = _do
  self.modes = {}
 def _dn(self):
  if not self.wifi.isConnected():
   raise OSError()
  return self.wifi.wlan_sta.ifconfig()[:2]
 def _ip(self, link):
  return self._cC.get(link.get('uid'), link.get('ip', ''))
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
   if self._dr:
    return {'stations': [], 'error': 'busy'}
   self._dr = True
   try:
    return await self._discover(manual)
   finally:
    self._dr = False
  if self._fx is not None:
   done, result = self._fx
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._fx = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._fx = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._dn()
   if manual is not None:
    ip = _eL(manual.get('ip'), net)
    try:
     info = _du(await _fh(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   from .evse_discovery import discover
   self.mark(b'find')
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_du(item, item['ip'], net))
    except (KeyError, ValueError):
     pass
   self._results = found
   self._cy = _now()
   return {'stations': found}
  except ValueError:
   return {'stations': [], 'error': 'invalid'}
  except Exception:
   return {'stations': [], 'error': 'offline'}
 async def save(self, body):
  if self._ed:
   return _eK('busy')
  self._ed = True
  try:
   return await self._fw(body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _eK('invalid')
  except OSError:
   return _eK('offline')
  finally:
   self._ed = False
 async def _fw(self, body):
  count, rows = (body['count'], body['stations'])
  if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
   return _eK('invalid')
  old = self.setting.links
  rev = self.setting._dL
  known = {link.get('uid'): link for link in old.values() if link.get('uid')}
  links, _dw, checks = ({}, [], [])
  used, addresses = (set(), set())
  for i, row in enumerate(rows, 1):
   mode, amps = (row['mode'], row['amps'])
   if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
    return _eK('invalid')
   _dw.append(amps)
   if mode == 'rs485':
    continue
   uid, ip = (row['uid'], row['ip'])
   if uid in used or ip in addresses:
    return _eK('duplicate')
   used.add(uid)
   addresses.add(ip)
   _fL = known.get(uid, {})
   key = row.get('key') or _fL.get('key')
   if not isinstance(key, str):
    return _eK('auth')
   link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': _fq(row['name'])}
   links[i] = link
   if link != old.get(i):
    _eL(ip, self._dn())
    checks.append((ip, Client(uid, link['key'])))
  for ip, client in checks:
   try:
    request = client.request()
    client.verify(request, await _fh(ip, request))
   except Exception:
    return _eK('auth')
  if rev != self.setting._dL:
   return _eK('busy')
  _cR = int(self.setting.config['in,EVSE-NUMBER'])
  removed = {}
  for i, link in old.items():
   if i > count and link.get('uid') not in used:
    links[i] = link
   if i <= _cR and link.get('uid') not in used:
    removed[i] = link
  try:
   self.setting._cV(_dw, links)
  except OSError:
   return _eK('save')
  for ip, client in checks:
   self._cC[client.uid] = ip
  self._fn.clear()
  if removed:
   self._fi = _now()
   await self._eJ(removed, self._fB, self.setting._dL)
  self._cC = {uid: ip for uid, ip in self._cC.items() if uid in used}
  return {'process': True}
 def holding(self):
  if self._fi is not None:
   if 0 <= _age(self._fi) < _dc + _aL:
    return True
   self._fi = None
  return False
 async def _fB(self, i, link):
  ip = _eL(self._ip(link), self._dn())
  client = Client(link['uid'], link['key'])
  request = client.request()
  nonce, _ = client.verify(request, await _fh(ip, request))
  request = client.request(0, nonce)
  client.verify(request, await _fh(ip, request))
  return True
 def _eN(self, uid):
  return self._ec.get(uid, (0, 0))[0] >= 5
 async def _read(self, i, link):
  net = self._dn()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._fn and self._cy is not None and (0 <= _age(self._cy) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _eL(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  try:
   reply = await _fh(ip, body)
  except (OSError, asyncio.TimeoutError):
   if not 0 <= _age(self._dt) < 1100 or self._eN(uid):
    raise
   body = client.request()
   started = _now()
   reply = await _fh(ip, body)
  nonce, state = client.verify(body, reply)
  self._cC[uid] = ip
  online, configured, _eq, _ev = state
  if not online or _ev not in (1, 2, 3, 4):
   return None
  self._dp[i] = (started, ip, client, nonce)
  if client.mode:
   self.modes[i] = client.mode
  return (configured, _eq, 3 if _ev == 4 else _ev)
 async def _eP(self, i, limit):
  amps, source, free = limit
  started, ip, client, nonce = self._dp.pop(i)
  if not 0 <= _age(started) < _aL:
   return None
  _eL(ip, self._dn())
  body = client.request(amps, nonce, source, free)
  _, state = client.verify(body, await _fh(ip, body, 1500))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._dy else True
 async def _eJ(self, jobs, action, _dL):
  todo = list(jobs)
  results = {}
  start = self._dt = _now()
  async def _fb():
   while todo and 0 <= _age(start) < 1100 and (_dL == self.setting._dL):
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
 async def _dJ(self, jobs, _dL):
  self._dp = {}
  self.modes = {}
  now = _now()
  turn = {}
  for i, link in jobs.items():
   uid = link.get('uid')
   if not self._eN(uid) or not 0 <= _age(self._ec[uid][1]) < 5000:
    turn[i] = link
  self.mark(b'st-read')
  result = await self._eJ(turn, self._read, _dL)
  _eX = {}
  for i, link in jobs.items():
   uid = link.get('uid')
   if i not in result:
    if uid in self._ec:
     _eX[uid] = self._ec[uid]
   elif result[i] is None:
    _eX[uid] = (min(5, self._ec.get(uid, (0, 0))[0] + 1), now)
  self._ec = _eX
  self._fn = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._fn:
   if self._fx is None and (self._cy is None or not 0 <= _age(self._cy) < 15000):
    self._results = []
    self._cy = _now()
    asyncio.create_task(self.search())
  return result
 async def _db(self, _dw, _dL):
  self.mark(b'st-write')
  return await self._eJ(_dw, self._eP, _dL)
