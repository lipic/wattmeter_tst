import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _cU, _aI
else:
 import asyncio
 from .evse_auth import Client, _cU, _aI
def _now():
 if hasattr(time, 'ticks_ms'):
  return time.ticks_ms()
 return int(time.monotonic() * 1000)
def _age(start):
 if hasattr(time, 'ticks_diff'):
  return time.ticks_diff(time.ticks_ms(), start)
 return _now() - start
def _db(ip):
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
def _eo(ip, net):
 own, mask = net
 addr, host, bits = (_db(ip), _db(own), _db(mask))
 _eB = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _eB < host < _eB + hosts) or (not _eB < addr < _eB + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _eR(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _di(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _eo(ip, net), 'name': _eR(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _eL(ip, command):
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
async def _eI(ip, command=None):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_eL(ip, command), 850)
 return await asyncio.wait_for(_eL(ip, command), 1)
def _en(code):
 return {'process': False, 'error': code}
class _aK:
 _dr = _cU
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._dJ = False
  self._eX = None
  self._dg = False
  self._cp = None
  self._results = []
  self._cu = {}
  self._eO = set()
  self._eJ = None
  self._df = {}
  self.modes = {}
 def _de(self):
  if not self.wifi.isConnected():
   raise OSError()
  return self.wifi.wlan_sta.ifconfig()[:2]
 def _ip(self, link):
  return self._cu.get(link.get('uid'), link.get('ip', ''))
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
   if self._dg:
    return {'stations': [], 'error': 'busy'}
   self._dg = True
   try:
    return await self._discover(manual)
   finally:
    self._dg = False
  if self._eX is not None:
   done, result = self._eX
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._eX = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._eX = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._de()
   if manual is not None:
    ip = _eo(manual.get('ip'), net)
    try:
     info = _di(await _eI(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   from .evse_discovery import discover
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_di(item, item['ip'], net))
    except (KeyError, ValueError):
     pass
   self._results = found
   self._cp = _now()
   return {'stations': found}
  except ValueError:
   return {'stations': [], 'error': 'invalid'}
  except Exception:
   return {'stations': [], 'error': 'offline'}
 async def save(self, body):
  if self._dJ:
   return _en('busy')
  self._dJ = True
  try:
   return await self._eW(body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _en('invalid')
  except OSError:
   return _en('offline')
  finally:
   self._dJ = False
 async def _eW(self, body):
  count, rows = (body['count'], body['stations'])
  if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
   return _en('invalid')
  old = self.setting.links
  rev = self.setting._dy
  known = {link.get('uid'): link for link in old.values() if link.get('uid')}
  links, _dk, checks = ({}, [], [])
  used, addresses = (set(), set())
  for i, row in enumerate(rows, 1):
   mode, amps = (row['mode'], row['amps'])
   if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
    return _en('invalid')
   _dk.append(amps)
   if mode == 'rs485':
    continue
   uid, ip = (row['uid'], row['ip'])
   if uid in used or ip in addresses:
    return _en('duplicate')
   used.add(uid)
   addresses.add(ip)
   _fk = known.get(uid, {})
   key = row.get('key') or _fk.get('key')
   if not isinstance(key, str):
    return _en('auth')
   link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': _eR(row['name'])}
   links[i] = link
   if link != old.get(i):
    _eo(ip, self._de())
    checks.append((ip, Client(uid, link['key'])))
  for ip, client in checks:
   try:
    request = client.request()
    client.verify(request, await _eI(ip, request))
   except Exception:
    return _en('auth')
  if rev != self.setting._dy:
   return _en('busy')
  _cJ = int(self.setting.config['in,EVSE-NUMBER'])
  removed = {}
  for i, link in old.items():
   if i > count and link.get('uid') not in used:
    links[i] = link
   if i <= _cJ and link.get('uid') not in used:
    removed[i] = link
  try:
   self.setting._cN(_dk, links)
  except OSError:
   return _en('save')
  for ip, client in checks:
   self._cu[client.uid] = ip
  self._eO.clear()
  if removed:
   self._eJ = _now()
   await self._em(removed, self._fa, self.setting._dy)
  self._cu = {uid: ip for uid, ip in self._cu.items() if uid in used}
  return {'process': True}
 def holding(self):
  if self._eJ is not None:
   if 0 <= _age(self._eJ) < _cU + _aI:
    return True
   self._eJ = None
  return False
 async def _fa(self, i, link):
  ip = _eo(self._ip(link), self._de())
  client = Client(link['uid'], link['key'])
  request = client.request()
  nonce, _ = client.verify(request, await _eI(ip, request))
  request = client.request(0, nonce)
  client.verify(request, await _eI(ip, request))
  return True
 async def _read(self, i, link):
  net = self._de()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._eO and self._cp is not None and (0 <= _age(self._cp) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _eo(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  nonce, state = client.verify(body, await _eI(ip, body))
  self._cu[uid] = ip
  online, configured, _dW, _ea = state
  if not online or _ea not in (1, 2, 3, 4):
   return None
  self._df[i] = (started, ip, client, nonce)
  if client.mode:
   self.modes[i] = client.mode
  return (configured, _dW, 3 if _ea == 4 else _ea)
 async def _er(self, i, limit):
  amps, source = limit
  started, ip, client, nonce = self._df.pop(i)
  if not 0 <= _age(started) < _aI:
   return None
  _eo(ip, self._de())
  body = client.request(amps, nonce, source)
  _, state = client.verify(body, await _eI(ip, body))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._dm else True
 async def _em(self, jobs, action, _dy):
  todo = list(jobs)
  results = {}
  start = _now()
  async def _eC():
   while todo and 0 <= _age(start) < 1100 and (_dy == self.setting._dy):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(_eC() for _ in range(min(3, len(todo)))))
  else:
   await _eC()
  return results
 async def _dw(self, jobs, _dy):
  self._df = {}
  self.modes = {}
  result = await self._em(jobs, self._read, _dy)
  self._eO = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._eO:
   if self._eX is None and (self._cp is None or not 0 <= _age(self._cp) < 15000):
    self._results = []
    self._cp = _now()
    asyncio.create_task(self.search())
  return result
 async def _cT(self, _dk, _dy):
  return await self._em(_dk, self._er, _dy)
