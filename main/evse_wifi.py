import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _db, _aL
else:
 import asyncio
 from .evse_auth import Client, _db, _aL
def _now():
 if hasattr(time, 'ticks_ms'):
  return time.ticks_ms()
 return int(time.monotonic() * 1000)
def _age(start):
 if hasattr(time, 'ticks_diff'):
  return time.ticks_diff(time.ticks_ms(), start)
 return _now() - start
def _dj(ip):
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
def _eD(ip, net):
 own, mask = net
 addr, host, bits = (_dj(ip), _dj(own), _dj(mask))
 _eQ = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _eQ < host < _eQ + hosts) or (not _eQ < addr < _eQ + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _fg(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _dr(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _eD(ip, net), 'name': _fg(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _fa(ip, command):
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
async def _eX(ip, command=None, ms=1000):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_fa(ip, command), ms)
 return await asyncio.wait_for(_fa(ip, command), ms / 1000)
def _eC(code):
 return {'process': False, 'error': code}
class _aN:
 _dA = _db
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._dV = False
  self._fm = None
  self._do = False
  self._cx = None
  self._results = []
  self._cB = {}
  self._fd = set()
  self._eY = None
  self._dq = _now()
  self._dn = {}
  self.modes = {}
 def _dm(self):
  if not self.wifi.isConnected():
   raise OSError()
  return self.wifi.wlan_sta.ifconfig()[:2]
 def _ip(self, link):
  return self._cB.get(link.get('uid'), link.get('ip', ''))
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
  if self._fm is not None:
   done, result = self._fm
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._fm = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._fm = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._dm()
   if manual is not None:
    ip = _eD(manual.get('ip'), net)
    try:
     info = _dr(await _eX(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   from .evse_discovery import discover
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
  if self._dV:
   return _eC('busy')
  self._dV = True
  try:
   return await self._fl(body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _eC('invalid')
  except OSError:
   return _eC('offline')
  finally:
   self._dV = False
 async def _fl(self, body):
  count, rows = (body['count'], body['stations'])
  if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
   return _eC('invalid')
  old = self.setting.links
  rev = self.setting._dH
  known = {link.get('uid'): link for link in old.values() if link.get('uid')}
  links, _dt, checks = ({}, [], [])
  used, addresses = (set(), set())
  for i, row in enumerate(rows, 1):
   mode, amps = (row['mode'], row['amps'])
   if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
    return _eC('invalid')
   _dt.append(amps)
   if mode == 'rs485':
    continue
   uid, ip = (row['uid'], row['ip'])
   if uid in used or ip in addresses:
    return _eC('duplicate')
   used.add(uid)
   addresses.add(ip)
   _fA = known.get(uid, {})
   key = row.get('key') or _fA.get('key')
   if not isinstance(key, str):
    return _eC('auth')
   link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': _fg(row['name'])}
   links[i] = link
   if link != old.get(i):
    _eD(ip, self._dm())
    checks.append((ip, Client(uid, link['key'])))
  for ip, client in checks:
   try:
    request = client.request()
    client.verify(request, await _eX(ip, request))
   except Exception:
    return _eC('auth')
  if rev != self.setting._dH:
   return _eC('busy')
  _cQ = int(self.setting.config['in,EVSE-NUMBER'])
  removed = {}
  for i, link in old.items():
   if i > count and link.get('uid') not in used:
    links[i] = link
   if i <= _cQ and link.get('uid') not in used:
    removed[i] = link
  try:
   self.setting._cU(_dt, links)
  except OSError:
   return _eC('save')
  for ip, client in checks:
   self._cB[client.uid] = ip
  self._fd.clear()
  if removed:
   self._eY = _now()
   await self._eB(removed, self._fp, self.setting._dH)
  self._cB = {uid: ip for uid, ip in self._cB.items() if uid in used}
  return {'process': True}
 def holding(self):
  if self._eY is not None:
   if 0 <= _age(self._eY) < _db + _aL:
    return True
   self._eY = None
  return False
 async def _fp(self, i, link):
  ip = _eD(self._ip(link), self._dm())
  client = Client(link['uid'], link['key'])
  request = client.request()
  nonce, _ = client.verify(request, await _eX(ip, request))
  request = client.request(0, nonce)
  client.verify(request, await _eX(ip, request))
  return True
 async def _read(self, i, link):
  net = self._dm()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._fd and self._cx is not None and (0 <= _age(self._cx) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _eD(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  try:
   reply = await _eX(ip, body)
  except (OSError, asyncio.TimeoutError):
   if not 0 <= _age(self._dq) < 1100:
    raise
   body = client.request()
   started = _now()
   reply = await _eX(ip, body)
  nonce, state = client.verify(body, reply)
  self._cB[uid] = ip
  online, configured, _ei, _en = state
  if not online or _en not in (1, 2, 3, 4):
   return None
  self._dn[i] = (started, ip, client, nonce)
  if client.mode:
   self.modes[i] = client.mode
  return (configured, _ei, 3 if _en == 4 else _en)
 async def _eG(self, i, limit):
  amps, source, free = limit
  started, ip, client, nonce = self._dn.pop(i)
  if not 0 <= _age(started) < _aL:
   return None
  _eD(ip, self._dm())
  body = client.request(amps, nonce, source, free)
  _, state = client.verify(body, await _eX(ip, body, 1500))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._dv else True
 async def _eB(self, jobs, action, _dH):
  todo = list(jobs)
  results = {}
  start = self._dq = _now()
  async def _eR():
   while todo and 0 <= _age(start) < 1100 and (_dH == self.setting._dH):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(_eR() for _ in range(min(3, len(todo)))))
  else:
   await _eR()
  return results
 async def _dF(self, jobs, _dH):
  self._dn = {}
  self.modes = {}
  result = await self._eB(jobs, self._read, _dH)
  self._fd = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._fd:
   if self._fm is None and (self._cx is None or not 0 <= _age(self._cx) < 15000):
    self._results = []
    self._cx = _now()
    asyncio.create_task(self.search())
  return result
 async def _da(self, _dt, _dH):
  return await self._eB(_dt, self._eG, _dH)
