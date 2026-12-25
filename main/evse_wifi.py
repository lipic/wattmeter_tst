import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _cN, _aH
else:
 import asyncio
 from .evse_auth import Client, _cN, _aH
def _now():
 if hasattr(time, 'ticks_ms'):
  return time.ticks_ms()
 return int(time.monotonic() * 1000)
def _age(start):
 if hasattr(time, 'ticks_diff'):
  return time.ticks_diff(time.ticks_ms(), start)
 return _now() - start
def _cU(ip):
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
def _ec(ip, net):
 own, mask = net
 addr, host, bits = (_cU(ip), _cU(own), _cU(mask))
 _eo = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _eo < host < _eo + hosts) or (not _eo < addr < _eo + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _eB(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _db(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _ec(ip, net), 'name': _eB(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _ew(ip, command):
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
async def _et(ip, command=None):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_ew(ip, command), 850)
 return await asyncio.wait_for(_ew(ip, command), 1)
def _eb(code):
 return {'process': False, 'error': code}
class _aJ:
 _dk = _cN
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._dA = False
  self._eH = None
  self._cZ = False
  self._ck = None
  self._results = []
  self._co = {}
  self._ez = set()
  self._eu = None
  self._cY = {}
 def _cX(self):
  if not self.wifi.isConnected():
   raise OSError()
  return self.wifi.wlan_sta.ifconfig()[:2]
 def _ip(self, link):
  return self._co.get(link.get('uid'), link.get('ip', ''))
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
   if self._cZ:
    return {'stations': [], 'error': 'busy'}
   self._cZ = True
   try:
    return await self._discover(manual)
   finally:
    self._cZ = False
  if self._eH is not None:
   done, result = self._eH
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._eH = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._eH = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._cX()
   if manual is not None:
    ip = _ec(manual.get('ip'), net)
    try:
     info = _db(await _et(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   from .evse_discovery import discover
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_db(item, item['ip'], net))
    except (KeyError, ValueError):
     pass
   self._results = found
   self._ck = _now()
   return {'stations': found}
  except ValueError:
   return {'stations': [], 'error': 'invalid'}
  except Exception:
   return {'stations': [], 'error': 'offline'}
 async def save(self, body):
  if self._dA:
   return _eb('busy')
  self._dA = True
  try:
   return await self._eG(body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _eb('invalid')
  except OSError:
   return _eb('offline')
  finally:
   self._dA = False
 async def _eG(self, body):
  count, rows = (body['count'], body['stations'])
  if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
   return _eb('invalid')
  old = self.setting.links
  rev = self.setting._dr
  known = {link.get('uid'): link for link in old.values() if link.get('uid')}
  links, _dd, checks = ({}, [], [])
  used, addresses = (set(), set())
  for i, row in enumerate(rows, 1):
   mode, amps = (row['mode'], row['amps'])
   if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
    return _eb('invalid')
   _dd.append(amps)
   if mode == 'rs485':
    continue
   uid, ip = (row['uid'], row['ip'])
   if uid in used or ip in addresses:
    return _eb('duplicate')
   used.add(uid)
   addresses.add(ip)
   _eU = known.get(uid, {})
   key = row.get('key') or _eU.get('key')
   if not isinstance(key, str):
    return _eb('auth')
   link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': _eB(row['name'])}
   links[i] = link
   if link != old.get(i):
    _ec(ip, self._cX())
    checks.append((ip, Client(uid, link['key'])))
  for ip, client in checks:
   try:
    request = client.request()
    client.verify(request, await _et(ip, request))
   except Exception:
    return _eb('auth')
  if rev != self.setting._dr:
   return _eb('busy')
  _cD = int(self.setting.config['in,EVSE-NUMBER'])
  removed = {}
  for i, link in old.items():
   if i > count and link.get('uid') not in used:
    links[i] = link
   if i <= _cD and link.get('uid') not in used:
    removed[i] = link
  try:
   self.setting._cG(_dd, links)
  except OSError:
   return _eb('save')
  for ip, client in checks:
   self._co[client.uid] = ip
  self._ez.clear()
  if removed:
   self._eu = _now()
   await self._ea(removed, self._eK, self.setting._dr)
  self._co = {uid: ip for uid, ip in self._co.items() if uid in used}
  return {'process': True}
 def holding(self):
  if self._eu is not None:
   if 0 <= _age(self._eu) < _cN + _aH:
    return True
   self._eu = None
  return False
 async def _eK(self, i, link):
  ip = _ec(self._ip(link), self._cX())
  client = Client(link['uid'], link['key'])
  request = client.request()
  nonce, _ = client.verify(request, await _et(ip, request))
  request = client.request(0, nonce)
  client.verify(request, await _et(ip, request))
  return True
 async def _read(self, i, link):
  net = self._cX()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._ez and self._ck is not None and (0 <= _age(self._ck) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _ec(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  nonce, state = client.verify(body, await _et(ip, body))
  self._co[uid] = ip
  online, configured, _dN, _dR = state
  if not online or _dR not in (1, 2, 3, 4):
   return None
  self._cY[i] = (started, ip, client, nonce)
  return (configured, _dN, 3 if _dR == 4 else _dR)
 async def _ef(self, i, limit):
  amps, source = limit
  started, ip, client, nonce = self._cY.pop(i)
  if not 0 <= _age(started) < _aH:
   return None
  _ec(ip, self._cX())
  body = client.request(amps, nonce, source)
  _, state = client.verify(body, await _et(ip, body))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._df else True
 async def _ea(self, jobs, action, _dr):
  todo = list(jobs)
  results = {}
  start = _now()
  async def _ep():
   while todo and 0 <= _age(start) < 1100 and (_dr == self.setting._dr):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(_ep() for _ in range(min(3, len(todo)))))
  else:
   await _ep()
  return results
 async def _dp(self, jobs, _dr):
  self._cY = {}
  result = await self._ea(jobs, self._read, _dr)
  self._ez = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._ez:
   if self._eH is None and (self._ck is None or not 0 <= _age(self._ck) < 15000):
    self._results = []
    self._ck = _now()
    asyncio.create_task(self.search())
  return result
 async def _cM(self, _dd, _dr):
  return await self._ea(_dd, self._ef, _dr)
