import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _cZ, _aL
else:
 import asyncio
 from .evse_auth import Client, _cZ, _aL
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
def _ez(ip, net):
 own, mask = net
 addr, host, bits = (_dh(ip), _dh(own), _dh(mask))
 _eM = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _eM < host < _eM + hosts) or (not _eM < addr < _eM + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _fc(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _dp(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _ez(ip, net), 'name': _fc(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _eW(ip, command):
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
async def _eT(ip, command=None, ms=1000):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_eW(ip, command), ms)
 return await asyncio.wait_for(_eW(ip, command), ms / 1000)
def _ey(code):
 return {'process': False, 'error': code}
class _aN:
 _dy = _cZ
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._dS = False
  self._fi = None
  self._dm = False
  self._cv = None
  self._results = []
  self._cz = {}
  self._eZ = set()
  self._eU = None
  self._do = _now()
  self._dl = {}
  self.modes = {}
 def _dk(self):
  if not self.wifi.isConnected():
   raise OSError()
  return self.wifi.wlan_sta.ifconfig()[:2]
 def _ip(self, link):
  return self._cz.get(link.get('uid'), link.get('ip', ''))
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
   if self._dm:
    return {'stations': [], 'error': 'busy'}
   self._dm = True
   try:
    return await self._discover(manual)
   finally:
    self._dm = False
  if self._fi is not None:
   done, result = self._fi
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._fi = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._fi = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._dk()
   if manual is not None:
    ip = _ez(manual.get('ip'), net)
    try:
     info = _dp(await _eT(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   from .evse_discovery import discover
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_dp(item, item['ip'], net))
    except (KeyError, ValueError):
     pass
   self._results = found
   self._cv = _now()
   return {'stations': found}
  except ValueError:
   return {'stations': [], 'error': 'invalid'}
  except Exception:
   return {'stations': [], 'error': 'offline'}
 async def save(self, body):
  if self._dS:
   return _ey('busy')
  self._dS = True
  try:
   return await self._fh(body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _ey('invalid')
  except OSError:
   return _ey('offline')
  finally:
   self._dS = False
 async def _fh(self, body):
  count, rows = (body['count'], body['stations'])
  if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
   return _ey('invalid')
  old = self.setting.links
  rev = self.setting._dF
  known = {link.get('uid'): link for link in old.values() if link.get('uid')}
  links, _dr, checks = ({}, [], [])
  used, addresses = (set(), set())
  for i, row in enumerate(rows, 1):
   mode, amps = (row['mode'], row['amps'])
   if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
    return _ey('invalid')
   _dr.append(amps)
   if mode == 'rs485':
    continue
   uid, ip = (row['uid'], row['ip'])
   if uid in used or ip in addresses:
    return _ey('duplicate')
   used.add(uid)
   addresses.add(ip)
   _fw = known.get(uid, {})
   key = row.get('key') or _fw.get('key')
   if not isinstance(key, str):
    return _ey('auth')
   link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': _fc(row['name'])}
   links[i] = link
   if link != old.get(i):
    _ez(ip, self._dk())
    checks.append((ip, Client(uid, link['key'])))
  for ip, client in checks:
   try:
    request = client.request()
    client.verify(request, await _eT(ip, request))
   except Exception:
    return _ey('auth')
  if rev != self.setting._dF:
   return _ey('busy')
  _cO = int(self.setting.config['in,EVSE-NUMBER'])
  removed = {}
  for i, link in old.items():
   if i > count and link.get('uid') not in used:
    links[i] = link
   if i <= _cO and link.get('uid') not in used:
    removed[i] = link
  try:
   self.setting._cS(_dr, links)
  except OSError:
   return _ey('save')
  for ip, client in checks:
   self._cz[client.uid] = ip
  self._eZ.clear()
  if removed:
   self._eU = _now()
   await self._ex(removed, self._fl, self.setting._dF)
  self._cz = {uid: ip for uid, ip in self._cz.items() if uid in used}
  return {'process': True}
 def holding(self):
  if self._eU is not None:
   if 0 <= _age(self._eU) < _cZ + _aL:
    return True
   self._eU = None
  return False
 async def _fl(self, i, link):
  ip = _ez(self._ip(link), self._dk())
  client = Client(link['uid'], link['key'])
  request = client.request()
  nonce, _ = client.verify(request, await _eT(ip, request))
  request = client.request(0, nonce)
  client.verify(request, await _eT(ip, request))
  return True
 async def _read(self, i, link):
  net = self._dk()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._eZ and self._cv is not None and (0 <= _age(self._cv) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _ez(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  try:
   reply = await _eT(ip, body)
  except (OSError, asyncio.TimeoutError):
   if not 0 <= _age(self._do) < 1100:
    raise
   body = client.request()
   started = _now()
   reply = await _eT(ip, body)
  nonce, state = client.verify(body, reply)
  self._cz[uid] = ip
  online, configured, _ef, _ek = state
  if not online or _ek not in (1, 2, 3, 4):
   return None
  self._dl[i] = (started, ip, client, nonce)
  if client.mode:
   self.modes[i] = client.mode
  return (configured, _ef, 3 if _ek == 4 else _ek)
 async def _eC(self, i, limit):
  amps, source = limit
  started, ip, client, nonce = self._dl.pop(i)
  if not 0 <= _age(started) < _aL:
   return None
  _ez(ip, self._dk())
  body = client.request(amps, nonce, source)
  _, state = client.verify(body, await _eT(ip, body, 1500))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._dt else True
 async def _ex(self, jobs, action, _dF):
  todo = list(jobs)
  results = {}
  start = self._do = _now()
  async def _eN():
   while todo and 0 <= _age(start) < 1100 and (_dF == self.setting._dF):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(_eN() for _ in range(min(3, len(todo)))))
  else:
   await _eN()
  return results
 async def _dD(self, jobs, _dF):
  self._dl = {}
  self.modes = {}
  result = await self._ex(jobs, self._read, _dF)
  self._eZ = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._eZ:
   if self._fi is None and (self._cv is None or not 0 <= _age(self._cv) < 15000):
    self._results = []
    self._cv = _now()
    asyncio.create_task(self.search())
  return result
 async def _cY(self, _dr, _dF):
  return await self._ex(_dr, self._eC, _dF)
