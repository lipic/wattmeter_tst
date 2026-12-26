import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _cS, _aH
else:
 import asyncio
 from .evse_auth import Client, _cS, _aH
def _now():
 if hasattr(time, 'ticks_ms'):
  return time.ticks_ms()
 return int(time.monotonic() * 1000)
def _age(start):
 if hasattr(time, 'ticks_diff'):
  return time.ticks_diff(time.ticks_ms(), start)
 return _now() - start
def _cZ(ip):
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
def _ek(ip, net):
 own, mask = net
 addr, host, bits = (_cZ(ip), _cZ(own), _cZ(mask))
 _ew = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _ew < host < _ew + hosts) or (not _ew < addr < _ew + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _eM(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _dg(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _ek(ip, net), 'name': _eM(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _eG(ip, command):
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
async def _eD(ip, command=None):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_eG(ip, command), 850)
 return await asyncio.wait_for(_eG(ip, command), 1)
def _ej(code):
 return {'process': False, 'error': code}
class _aJ:
 _dp = _cS
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._dH = False
  self._eS = None
  self._de = False
  self._cn = None
  self._results = []
  self._cr = {}
  self._eJ = set()
  self._eE = None
  self._dd = {}
  self.modes = {}
 def _dc(self):
  if not self.wifi.isConnected():
   raise OSError()
  return self.wifi.wlan_sta.ifconfig()[:2]
 def _ip(self, link):
  return self._cr.get(link.get('uid'), link.get('ip', ''))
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
   if self._de:
    return {'stations': [], 'error': 'busy'}
   self._de = True
   try:
    return await self._discover(manual)
   finally:
    self._de = False
  if self._eS is not None:
   done, result = self._eS
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._eS = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._eS = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._dc()
   if manual is not None:
    ip = _ek(manual.get('ip'), net)
    try:
     info = _dg(await _eD(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   from .evse_discovery import discover
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_dg(item, item['ip'], net))
    except (KeyError, ValueError):
     pass
   self._results = found
   self._cn = _now()
   return {'stations': found}
  except ValueError:
   return {'stations': [], 'error': 'invalid'}
  except Exception:
   return {'stations': [], 'error': 'offline'}
 async def save(self, body):
  if self._dH:
   return _ej('busy')
  self._dH = True
  try:
   return await self._eR(body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _ej('invalid')
  except OSError:
   return _ej('offline')
  finally:
   self._dH = False
 async def _eR(self, body):
  count, rows = (body['count'], body['stations'])
  if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
   return _ej('invalid')
  old = self.setting.links
  rev = self.setting._dw
  known = {link.get('uid'): link for link in old.values() if link.get('uid')}
  links, _di, checks = ({}, [], [])
  used, addresses = (set(), set())
  for i, row in enumerate(rows, 1):
   mode, amps = (row['mode'], row['amps'])
   if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
    return _ej('invalid')
   _di.append(amps)
   if mode == 'rs485':
    continue
   uid, ip = (row['uid'], row['ip'])
   if uid in used or ip in addresses:
    return _ej('duplicate')
   used.add(uid)
   addresses.add(ip)
   _ff = known.get(uid, {})
   key = row.get('key') or _ff.get('key')
   if not isinstance(key, str):
    return _ej('auth')
   link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': _eM(row['name'])}
   links[i] = link
   if link != old.get(i):
    _ek(ip, self._dc())
    checks.append((ip, Client(uid, link['key'])))
  for ip, client in checks:
   try:
    request = client.request()
    client.verify(request, await _eD(ip, request))
   except Exception:
    return _ej('auth')
  if rev != self.setting._dw:
   return _ej('busy')
  _cH = int(self.setting.config['in,EVSE-NUMBER'])
  removed = {}
  for i, link in old.items():
   if i > count and link.get('uid') not in used:
    links[i] = link
   if i <= _cH and link.get('uid') not in used:
    removed[i] = link
  try:
   self.setting._cL(_di, links)
  except OSError:
   return _ej('save')
  for ip, client in checks:
   self._cr[client.uid] = ip
  self._eJ.clear()
  if removed:
   self._eE = _now()
   await self._ei(removed, self._eV, self.setting._dw)
  self._cr = {uid: ip for uid, ip in self._cr.items() if uid in used}
  return {'process': True}
 def holding(self):
  if self._eE is not None:
   if 0 <= _age(self._eE) < _cS + _aH:
    return True
   self._eE = None
  return False
 async def _eV(self, i, link):
  ip = _ek(self._ip(link), self._dc())
  client = Client(link['uid'], link['key'])
  request = client.request()
  nonce, _ = client.verify(request, await _eD(ip, request))
  request = client.request(0, nonce)
  client.verify(request, await _eD(ip, request))
  return True
 async def _read(self, i, link):
  net = self._dc()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._eJ and self._cn is not None and (0 <= _age(self._cn) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _ek(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  nonce, state = client.verify(body, await _eD(ip, body))
  self._cr[uid] = ip
  online, configured, _dU, _dY = state
  if not online or _dY not in (1, 2, 3, 4):
   return None
  self._dd[i] = (started, ip, client, nonce)
  if client.mode:
   self.modes[i] = client.mode
  return (configured, _dU, 3 if _dY == 4 else _dY)
 async def _en(self, i, limit):
  amps, source = limit
  started, ip, client, nonce = self._dd.pop(i)
  if not 0 <= _age(started) < _aH:
   return None
  _ek(ip, self._dc())
  body = client.request(amps, nonce, source)
  _, state = client.verify(body, await _eD(ip, body))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._dk else True
 async def _ei(self, jobs, action, _dw):
  todo = list(jobs)
  results = {}
  start = _now()
  async def _ex():
   while todo and 0 <= _age(start) < 1100 and (_dw == self.setting._dw):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(_ex() for _ in range(min(3, len(todo)))))
  else:
   await _ex()
  return results
 async def _du(self, jobs, _dw):
  self._dd = {}
  self.modes = {}
  result = await self._ei(jobs, self._read, _dw)
  self._eJ = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._eJ:
   if self._eS is None and (self._cn is None or not 0 <= _age(self._cn) < 15000):
    self._results = []
    self._cn = _now()
    asyncio.create_task(self.search())
  return result
 async def _cR(self, _di, _dw):
  return await self._ei(_di, self._en, _dw)
