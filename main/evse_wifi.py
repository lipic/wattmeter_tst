import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _dc, _aM
else:
 import asyncio
 from .evse_auth import Client, _dc, _aM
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
def _eG(ip, net):
 own, mask = net
 addr, host, bits = (_dk(ip), _dk(own), _dk(mask))
 _eV = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _eV < host < _eV + hosts) or (not _eV < addr < _eV + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _fl(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _dt(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _eG(ip, net), 'name': _fl(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _ff(ip, command):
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
async def _fc(ip, command=None, ms=1000):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_ff(ip, command), ms)
 return await asyncio.wait_for(_ff(ip, command), ms / 1000)
def _do(step):
 pass
def _eF(code):
 return {'process': False, 'error': code}
class _aO:
 _dC = _dc
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._dY = False
  self._fr = None
  self._dq = False
  self._cy = None
  self._results = []
  self._cC = {}
  self._fi = set()
  self._dX = {}
  self._fd = None
  self._ds = _now()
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
   if self._dq:
    return {'stations': [], 'error': 'busy'}
   self._dq = True
   try:
    return await self._discover(manual)
   finally:
    self._dq = False
  if self._fr is not None:
   done, result = self._fr
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._fr = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._fr = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._dn()
   if manual is not None:
    ip = _eG(manual.get('ip'), net)
    try:
     info = _dt(await _fc(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   from .evse_discovery import discover
   self.mark(b'find')
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_dt(item, item['ip'], net))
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
  if self._dY:
   return _eF('busy')
  self._dY = True
  try:
   return await self._fq(body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _eF('invalid')
  except OSError:
   return _eF('offline')
  finally:
   self._dY = False
 async def _fq(self, body):
  count, rows = (body['count'], body['stations'])
  if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
   return _eF('invalid')
  old = self.setting.links
  rev = self.setting._dJ
  known = {link.get('uid'): link for link in old.values() if link.get('uid')}
  links, _dv, checks = ({}, [], [])
  used, addresses = (set(), set())
  for i, row in enumerate(rows, 1):
   mode, amps = (row['mode'], row['amps'])
   if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
    return _eF('invalid')
   _dv.append(amps)
   if mode == 'rs485':
    continue
   uid, ip = (row['uid'], row['ip'])
   if uid in used or ip in addresses:
    return _eF('duplicate')
   used.add(uid)
   addresses.add(ip)
   _fF = known.get(uid, {})
   key = row.get('key') or _fF.get('key')
   if not isinstance(key, str):
    return _eF('auth')
   link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': _fl(row['name'])}
   links[i] = link
   if link != old.get(i):
    _eG(ip, self._dn())
    checks.append((ip, Client(uid, link['key'])))
  for ip, client in checks:
   try:
    request = client.request()
    client.verify(request, await _fc(ip, request))
   except Exception:
    return _eF('auth')
  if rev != self.setting._dJ:
   return _eF('busy')
  _cR = int(self.setting.config['in,EVSE-NUMBER'])
  removed = {}
  for i, link in old.items():
   if i > count and link.get('uid') not in used:
    links[i] = link
   if i <= _cR and link.get('uid') not in used:
    removed[i] = link
  try:
   self.setting._cV(_dv, links)
  except OSError:
   return _eF('save')
  for ip, client in checks:
   self._cC[client.uid] = ip
  self._fi.clear()
  if removed:
   self._fd = _now()
   await self._eE(removed, self._fu, self.setting._dJ)
  self._cC = {uid: ip for uid, ip in self._cC.items() if uid in used}
  return {'process': True}
 def holding(self):
  if self._fd is not None:
   if 0 <= _age(self._fd) < _dc + _aM:
    return True
   self._fd = None
  return False
 async def _fu(self, i, link):
  ip = _eG(self._ip(link), self._dn())
  client = Client(link['uid'], link['key'])
  request = client.request()
  nonce, _ = client.verify(request, await _fc(ip, request))
  request = client.request(0, nonce)
  client.verify(request, await _fc(ip, request))
  return True
 def _eI(self, uid):
  return self._dX.get(uid, (0, 0))[0] >= 5
 async def _read(self, i, link):
  net = self._dn()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._fi and self._cy is not None and (0 <= _age(self._cy) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _eG(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  try:
   reply = await _fc(ip, body)
  except (OSError, asyncio.TimeoutError):
   if not 0 <= _age(self._ds) < 1100 or self._eI(uid):
    raise
   body = client.request()
   started = _now()
   reply = await _fc(ip, body)
  nonce, state = client.verify(body, reply)
  self._cC[uid] = ip
  online, configured, _el, _eq = state
  if not online or _eq not in (1, 2, 3, 4):
   return None
  self._dp[i] = (started, ip, client, nonce)
  if client.mode:
   self.modes[i] = client.mode
  return (configured, _el, 3 if _eq == 4 else _eq)
 async def _eK(self, i, limit):
  amps, source, free = limit
  started, ip, client, nonce = self._dp.pop(i)
  if not 0 <= _age(started) < _aM:
   return None
  _eG(ip, self._dn())
  body = client.request(amps, nonce, source, free)
  _, state = client.verify(body, await _fc(ip, body, 1500))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._dx else True
 async def _eE(self, jobs, action, _dJ):
  todo = list(jobs)
  results = {}
  start = self._ds = _now()
  async def _eW():
   while todo and 0 <= _age(start) < 1100 and (_dJ == self.setting._dJ):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(_eW() for _ in range(min(3, len(todo)))))
  else:
   await _eW()
  return results
 async def _dH(self, jobs, _dJ):
  self._dp = {}
  self.modes = {}
  now = _now()
  turn = {}
  for i, link in jobs.items():
   uid = link.get('uid')
   if not self._eI(uid) or not 0 <= _age(self._dX[uid][1]) < 5000:
    turn[i] = link
  self.mark(b'st-read')
  result = await self._eE(turn, self._read, _dJ)
  _eS = {}
  for i, link in jobs.items():
   uid = link.get('uid')
   if i not in result:
    if uid in self._dX:
     _eS[uid] = self._dX[uid]
   elif result[i] is None:
    _eS[uid] = (min(5, self._dX.get(uid, (0, 0))[0] + 1), now)
  self._dX = _eS
  self._fi = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._fi:
   if self._fr is None and (self._cy is None or not 0 <= _age(self._cy) < 15000):
    self._results = []
    self._cy = _now()
    asyncio.create_task(self.search())
  return result
 async def _db(self, _dv, _dJ):
  self.mark(b'st-write')
  return await self._eE(_dv, self._eK, _dJ)
