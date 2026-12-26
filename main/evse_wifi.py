import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _cW, _aJ
else:
 import asyncio
 from .evse_auth import Client, _cW, _aJ
def _now():
 if hasattr(time, 'ticks_ms'):
  return time.ticks_ms()
 return int(time.monotonic() * 1000)
def _age(start):
 if hasattr(time, 'ticks_diff'):
  return time.ticks_diff(time.ticks_ms(), start)
 return _now() - start
def _dd(ip):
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
def _et(ip, net):
 own, mask = net
 addr, host, bits = (_dd(ip), _dd(own), _dd(mask))
 _eG = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _eG < host < _eG + hosts) or (not _eG < addr < _eG + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _eW(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _dk(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _et(ip, net), 'name': _eW(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _eQ(ip, command):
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
async def _eN(ip, command=None):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_eQ(ip, command), 850)
 return await asyncio.wait_for(_eQ(ip, command), 1)
def _es(code):
 return {'process': False, 'error': code}
class _aL:
 _dt = _cW
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._dN = False
  self._fc = None
  self._di = False
  self._cr = None
  self._results = []
  self._cw = {}
  self._eT = set()
  self._eO = None
  self._dh = {}
  self.modes = {}
 def _dg(self):
  if not self.wifi.isConnected():
   raise OSError()
  return self.wifi.wlan_sta.ifconfig()[:2]
 def _ip(self, link):
  return self._cw.get(link.get('uid'), link.get('ip', ''))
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
   if self._di:
    return {'stations': [], 'error': 'busy'}
   self._di = True
   try:
    return await self._discover(manual)
   finally:
    self._di = False
  if self._fc is not None:
   done, result = self._fc
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._fc = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._fc = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._dg()
   if manual is not None:
    ip = _et(manual.get('ip'), net)
    try:
     info = _dk(await _eN(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   from .evse_discovery import discover
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_dk(item, item['ip'], net))
    except (KeyError, ValueError):
     pass
   self._results = found
   self._cr = _now()
   return {'stations': found}
  except ValueError:
   return {'stations': [], 'error': 'invalid'}
  except Exception:
   return {'stations': [], 'error': 'offline'}
 async def save(self, body):
  if self._dN:
   return _es('busy')
  self._dN = True
  try:
   return await self._fb(body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _es('invalid')
  except OSError:
   return _es('offline')
  finally:
   self._dN = False
 async def _fb(self, body):
  count, rows = (body['count'], body['stations'])
  if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
   return _es('invalid')
  old = self.setting.links
  rev = self.setting._dA
  known = {link.get('uid'): link for link in old.values() if link.get('uid')}
  links, _dm, checks = ({}, [], [])
  used, addresses = (set(), set())
  for i, row in enumerate(rows, 1):
   mode, amps = (row['mode'], row['amps'])
   if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
    return _es('invalid')
   _dm.append(amps)
   if mode == 'rs485':
    continue
   uid, ip = (row['uid'], row['ip'])
   if uid in used or ip in addresses:
    return _es('duplicate')
   used.add(uid)
   addresses.add(ip)
   _fq = known.get(uid, {})
   key = row.get('key') or _fq.get('key')
   if not isinstance(key, str):
    return _es('auth')
   link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': _eW(row['name'])}
   links[i] = link
   if link != old.get(i):
    _et(ip, self._dg())
    checks.append((ip, Client(uid, link['key'])))
  for ip, client in checks:
   try:
    request = client.request()
    client.verify(request, await _eN(ip, request))
   except Exception:
    return _es('auth')
  if rev != self.setting._dA:
   return _es('busy')
  _cL = int(self.setting.config['in,EVSE-NUMBER'])
  removed = {}
  for i, link in old.items():
   if i > count and link.get('uid') not in used:
    links[i] = link
   if i <= _cL and link.get('uid') not in used:
    removed[i] = link
  try:
   self.setting._cP(_dm, links)
  except OSError:
   return _es('save')
  for ip, client in checks:
   self._cw[client.uid] = ip
  self._eT.clear()
  if removed:
   self._eO = _now()
   await self._er(removed, self._ff, self.setting._dA)
  self._cw = {uid: ip for uid, ip in self._cw.items() if uid in used}
  return {'process': True}
 def holding(self):
  if self._eO is not None:
   if 0 <= _age(self._eO) < _cW + _aJ:
    return True
   self._eO = None
  return False
 async def _ff(self, i, link):
  ip = _et(self._ip(link), self._dg())
  client = Client(link['uid'], link['key'])
  request = client.request()
  nonce, _ = client.verify(request, await _eN(ip, request))
  request = client.request(0, nonce)
  client.verify(request, await _eN(ip, request))
  return True
 async def _read(self, i, link):
  net = self._dg()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._eT and self._cr is not None and (0 <= _age(self._cr) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _et(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  nonce, state = client.verify(body, await _eN(ip, body))
  self._cw[uid] = ip
  online, configured, _ea, _ee = state
  if not online or _ee not in (1, 2, 3, 4):
   return None
  self._dh[i] = (started, ip, client, nonce)
  if client.mode:
   self.modes[i] = client.mode
  return (configured, _ea, 3 if _ee == 4 else _ee)
 async def _ew(self, i, limit):
  amps, source = limit
  started, ip, client, nonce = self._dh.pop(i)
  if not 0 <= _age(started) < _aJ:
   return None
  _et(ip, self._dg())
  body = client.request(amps, nonce, source)
  _, state = client.verify(body, await _eN(ip, body))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._do else True
 async def _er(self, jobs, action, _dA):
  todo = list(jobs)
  results = {}
  start = _now()
  async def _eH():
   while todo and 0 <= _age(start) < 1100 and (_dA == self.setting._dA):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(_eH() for _ in range(min(3, len(todo)))))
  else:
   await _eH()
  return results
 async def _dy(self, jobs, _dA):
  self._dh = {}
  self.modes = {}
  result = await self._er(jobs, self._read, _dA)
  self._eT = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._eT:
   if self._fc is None and (self._cr is None or not 0 <= _age(self._cr) < 15000):
    self._results = []
    self._cr = _now()
    asyncio.create_task(self.search())
  return result
 async def _cV(self, _dm, _dA):
  return await self._er(_dm, self._ew, _dA)
