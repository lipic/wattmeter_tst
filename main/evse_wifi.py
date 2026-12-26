import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, _cY, _aJ
 from main.ondemand import load
else:
 import asyncio
 from .evse_auth import Client, _cY, _aJ
 from .ondemand import load
def _now():
 if hasattr(time, 'ticks_ms'):
  return time.ticks_ms()
 return int(time.monotonic() * 1000)
def _age(start):
 if hasattr(time, 'ticks_diff'):
  return time.ticks_diff(time.ticks_ms(), start)
 return _now() - start
def _dg(ip):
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
def _eJ(ip, net):
 own, mask = net
 addr, host, bits = (_dg(ip), _dg(own), _dg(mask))
 _eZ = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not _eZ < host < _eZ + hosts) or (not _eZ < addr < _eZ + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _fq(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _dq(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _eJ(ip, net), 'name': _fq(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _fk(ip, command):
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
async def _fh(ip, command=None, ms=1000):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_fk(ip, command), ms)
 return await asyncio.wait_for(_fk(ip, command), ms / 1000)
def _dl(step):
 pass
def _eI(code):
 return {'process': False, 'error': code}
class _aL:
 _dz = _cY
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._ea = False
  self._fx = None
  self._dn = False
  self._cw = None
  self._results = []
  self._cz = {}
  self._fn = set()
  self._dZ = {}
  self._fi = None
  self._dp = _now()
  self._dm = {}
  self.mark = _dl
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
   if self._dn:
    return {'stations': [], 'error': 'busy'}
   self._dn = True
   try:
    return await self._discover(manual)
   finally:
    self._dn = False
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
   net = self._dk()
   if manual is not None:
    ip = _eJ(manual.get('ip'), net)
    try:
     info = _dq(await _fh(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   discover = load('evse_discovery').discover
   self.mark(b'find')
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_dq(item, item['ip'], net))
    except (KeyError, ValueError):
     pass
   self._results = found
   self._cw = _now()
   return {'stations': found}
  except ValueError:
   return {'stations': [], 'error': 'invalid'}
  except Exception:
   return {'stations': [], 'error': 'offline'}
 async def save(self, body):
  if self._ea:
   return _eI('busy')
  self._ea = True
  try:
   return await load('evse_pair').save(self, body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _eI('invalid')
  except OSError:
   return _eI('offline')
  finally:
   self._ea = False
 def holding(self):
  if self._fi is not None:
   if 0 <= _age(self._fi) < _cY + _aJ:
    return True
   self._fi = None
  return False
 def _eL(self, uid):
  return self._dZ.get(uid, (0, 0))[0] >= 5
 async def _read(self, i, link):
  net = self._dk()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._fn and self._cw is not None and (0 <= _age(self._cw) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _eJ(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  try:
   reply = await _fh(ip, body)
  except (OSError, asyncio.TimeoutError):
   if not 0 <= _age(self._dp) < 1100 or self._eL(uid):
    raise
   body = client.request()
   started = _now()
   reply = await _fh(ip, body)
  nonce, state = client.verify(body, reply)
  self._cz[uid] = ip
  online, configured, _eo, _et = state
  if not online or _et not in (1, 2, 3, 4):
   return None
  self._dm[i] = (started, ip, client, nonce)
  if client.mode:
   self.modes[i] = client.mode
  return (configured, _eo, 3 if _et == 4 else _et)
 async def _eN(self, i, limit):
  amps, source, free = limit
  started, ip, client, nonce = self._dm.pop(i)
  if not 0 <= _age(started) < _aJ:
   return None
  _eJ(ip, self._dk())
  body = client.request(amps, nonce, source, free)
  _, state = client.verify(body, await _fh(ip, body, 1500))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client._du else True
 async def _eH(self, jobs, action, _dH):
  todo = list(jobs)
  results = {}
  start = self._dp = _now()
  async def _fa():
   while todo and 0 <= _age(start) < 1100 and (_dH == self.setting._dH):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(_fa() for _ in range(min(3, len(todo)))))
  else:
   await _fa()
  return results
 async def _dF(self, jobs, _dH):
  self._dm = {}
  self.modes = {}
  now = _now()
  turn = {}
  for i, link in jobs.items():
   uid = link.get('uid')
   if not self._eL(uid) or not 0 <= _age(self._dZ[uid][1]) < 5000:
    turn[i] = link
  self.mark(b'st-read')
  result = await self._eH(turn, self._read, _dH)
  _eW = {}
  for i, link in jobs.items():
   uid = link.get('uid')
   if i not in result:
    if uid in self._dZ:
     _eW[uid] = self._dZ[uid]
   elif result[i] is None:
    _eW[uid] = (min(5, self._dZ.get(uid, (0, 0))[0] + 1), now)
  self._dZ = _eW
  self._fn = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._fn:
   if self._fx is None and (self._cw is None or not 0 <= _age(self._cw) < 15000):
    self._results = []
    self._cw = _now()
    asyncio.create_task(self.search())
  return result
 async def _cX(self, _ds, _dH):
  self.mark(b'st-write')
  return await self._eH(_ds, self._eN, _dH)
