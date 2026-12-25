import json
import sys
import time
if sys.implementation.name == 'micropython':
 import uasyncio as asyncio
 from main.evse_auth import Client, LEASE_MS, CHALLENGE_MS
else:
 import asyncio
 from .evse_auth import Client, LEASE_MS, CHALLENGE_MS
def _now():
 if hasattr(time, 'ticks_ms'):
  return time.ticks_ms()
 return int(time.monotonic() * 1000)
def _age(start):
 if hasattr(time, 'ticks_diff'):
  return time.ticks_diff(time.ticks_ms(), start)
 return _now() - start
def _address(ip):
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
def _local(ip, net):
 own, mask = net
 addr, host, bits = (_address(ip), _address(own), _address(mask))
 subnet = host & bits
 hosts = 4294967295 ^ bits
 if not bits or hosts & hosts + 1 or host == addr or (not subnet < host < subnet + hosts) or (not subnet < addr < subnet + hosts) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
  raise ValueError()
 return ip
def _name(value):
 if not isinstance(value, str) or not value.strip() or len(value.encode()) > 32 or any((ord(c) < 32 or 127 <= ord(c) < 160 or c in ';<>&"|' for c in value)):
  raise ValueError()
 return value.strip()
def _station(info, ip, net):
 if not isinstance(info, dict) or info.get('ip') != ip or info.get('port') != 8000 or (info.get('type') != 4) or (info.get('version') != 1):
  raise ValueError()
 uid = info.get('uid')
 if not isinstance(uid, str) or not 12 <= len(uid) <= 32 or any((c not in '0123456789abcdef' for c in uid)):
  raise ValueError()
 return {'uid': uid, 'ip': _local(ip, net), 'name': _name(info.get('name')), 'port': 8000, 'version': 1, 'type': 4}
async def _http(ip, command):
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
async def _call(ip, command=None):
 if hasattr(asyncio, 'wait_for_ms'):
  return await asyncio.wait_for_ms(_http(ip, command), 850)
 return await asyncio.wait_for(_http(ip, command), 1)
def _error(code):
 return {'process': False, 'error': code}
class WifiStations:
 lease_ms = LEASE_MS
 def __init__(self, wifi, setting):
  self.wifi = wifi
  self.setting = setting
  self._saving = False
  self._scan = None
  self._probing = False
  self._searched = None
  self._results = []
  self._verified = {}
  self._lost = set()
  self._hold = None
  self._pending = {}
 def _network(self):
  if not self.wifi.isConnected():
   raise OSError()
  return self.wifi.wlan_sta.ifconfig()[:2]
 def _ip(self, link):
  return self._verified.get(link.get('uid'), link.get('ip', ''))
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
   if self._probing:
    return {'stations': [], 'error': 'busy'}
   self._probing = True
   try:
    return await self._discover(manual)
   finally:
    self._probing = False
  if self._scan is not None:
   done, result = self._scan
   await done.wait()
   return result
  done, result = (asyncio.Event(), {})
  self._scan = (done, result)
  try:
   result.update(await self._discover(None))
   return result
  finally:
   self._scan = None
   if not result:
    result.update({'stations': [], 'error': 'offline'})
   done.set()
 async def _discover(self, manual):
  try:
   net = self._network()
   if manual is not None:
    ip = _local(manual.get('ip'), net)
    try:
     info = _station(await _call(ip), ip, net)
     return {'stations': [info]}
    except Exception:
     return {'stations': [], 'error': 'not_found'}
   from .evse_discovery import discover
   found = []
   for item in await discover(net[0], net[1]):
    try:
     found.append(_station(item, item['ip'], net))
    except (KeyError, ValueError):
     pass
   self._results = found
   self._searched = _now()
   return {'stations': found}
  except ValueError:
   return {'stations': [], 'error': 'invalid'}
  except Exception:
   return {'stations': [], 'error': 'offline'}
 async def save(self, body):
  if self._saving:
   return _error('busy')
  self._saving = True
  try:
   return await self._save(body)
  except (ValueError, KeyError, TypeError, AttributeError):
   return _error('invalid')
  except OSError:
   return _error('offline')
  finally:
   self._saving = False
 async def _save(self, body):
  count, rows = (body['count'], body['stations'])
  if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
   return _error('invalid')
  old = self.setting.links
  rev = self.setting.revision
  known = {link.get('uid'): link for link in old.values() if link.get('uid')}
  links, currents, checks = ({}, [], [])
  used, addresses = (set(), set())
  for i, row in enumerate(rows, 1):
   mode, amps = (row['mode'], row['amps'])
   if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
    return _error('invalid')
   currents.append(amps)
   if mode == 'rs485':
    continue
   uid, ip = (row['uid'], row['ip'])
   if uid in used or ip in addresses:
    return _error('duplicate')
   used.add(uid)
   addresses.add(ip)
   saved = known.get(uid, {})
   key = row.get('key') or saved.get('key')
   if not isinstance(key, str):
    return _error('auth')
   link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': _name(row['name'])}
   links[i] = link
   if link != old.get(i):
    _local(ip, self._network())
    checks.append((ip, Client(uid, link['key'])))
  for ip, client in checks:
   try:
    request = client.request()
    client.verify(request, await _call(ip, request))
   except Exception:
    return _error('auth')
  if rev != self.setting.revision:
   return _error('busy')
  old_count = int(self.setting.config['in,EVSE-NUMBER'])
  removed = {}
  for i, link in old.items():
   if i > count and link.get('uid') not in used:
    links[i] = link
   if i <= old_count and link.get('uid') not in used:
    removed[i] = link
  try:
   self.setting.save_evse(currents, links)
  except OSError:
   return _error('save')
  for ip, client in checks:
   self._verified[client.uid] = ip
  self._lost.clear()
  if removed:
   self._hold = _now()
   await self._batch(removed, self._stop, self.setting.revision)
  self._verified = {uid: ip for uid, ip in self._verified.items() if uid in used}
  return {'process': True}
 def holding(self):
  if self._hold is not None:
   if 0 <= _age(self._hold) < LEASE_MS + CHALLENGE_MS:
    return True
   self._hold = None
  return False
 async def _stop(self, i, link):
  ip = _local(self._ip(link), self._network())
  client = Client(link['uid'], link['key'])
  request = client.request()
  nonce, _ = client.verify(request, await _call(ip, request))
  request = client.request(0, nonce)
  client.verify(request, await _call(ip, request))
  return True
 async def _read(self, i, link):
  net = self._network()
  uid = link['uid']
  ip = self._ip(link)
  if uid in self._lost and self._searched is not None and (0 <= _age(self._searched) < 20000):
   for info in self._results:
    if info['uid'] == uid:
     ip = info['ip']
     break
  _local(ip, net)
  client = Client(uid, link['key'])
  body = client.request()
  started = _now()
  nonce, state = client.verify(body, await _call(ip, body))
  self._verified[uid] = ip
  online, configured, offered, vehicle = state
  if not online or vehicle not in (1, 2, 3, 4):
   return None
  self._pending[i] = (started, ip, client, nonce)
  return (configured, offered, 3 if vehicle == 4 else vehicle)
 async def _write(self, i, limit):
  amps, source = limit
  started, ip, client, nonce = self._pending.pop(i)
  if not 0 <= _age(started) < CHALLENGE_MS:
   return None
  _local(ip, self._network())
  body = client.request(amps, nonce, source)
  _, state = client.verify(body, await _call(ip, body))
  if not state[0] or state[3] not in (1, 2, 3, 4):
   return None
  return client.telemetry if client.extended else True
 async def _batch(self, jobs, action, revision):
  todo = list(jobs)
  results = {}
  start = _now()
  async def worker():
   while todo and 0 <= _age(start) < 1100 and (revision == self.setting.revision):
    i = todo.pop(0)
    try:
     results[i] = await action(i, jobs[i])
    except Exception:
     results[i] = None
  if len(todo) > 1 and hasattr(asyncio, 'gather'):
   await asyncio.gather(*(worker() for _ in range(min(3, len(todo)))))
  else:
   await worker()
  return results
 async def read_all(self, jobs, revision):
  self._pending = {}
  result = await self._batch(jobs, self._read, revision)
  self._lost = {link.get('uid') for i, link in jobs.items() if result.get(i) is None}
  if self._lost:
   if self._scan is None and (self._searched is None or not 0 <= _age(self._searched) < 15000):
    self._results = []
    self._searched = _now()
    asyncio.create_task(self.search())
  return result
 async def write_all(self, currents, revision):
  return await self._batch(currents, self._write, revision)
