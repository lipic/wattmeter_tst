import select
import socket
import struct
import time
try:
 from uasyncio import sleep_ms
 from time import ticks_ms, ticks_diff
except ImportError:
 import asyncio
 async def sleep_ms(ms):
  await asyncio.sleep(ms / 1000)
 def ticks_ms():
  return int(time.monotonic() * 1000)
 def ticks_diff(a, b):
  return a - b
_UDP_PORT = 48800
_UDP_QUERY = b'VILMIO-EVSE/1?'
_UDP_PREFIX = b'VILMIO-EVSE/1 4 8000 '
_SERVICE = b'_vilmio-evse._tcp.local'
_MDNS = ('224.0.0.251', 5353)
_PTR = b'V1\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x0c_vilmio-evse\x04_tcp\x05local\x00\x00\x0c\x00\x01'
_MAX_RESULTS = 16
def _ipv4(ip):
 if not isinstance(ip, str):
  raise ValueError()
 raw = bytes((int(n) for n in ip.split('.')))
 if len(raw) != 4:
  raise ValueError()
 return int.from_bytes(raw, 'big')
def _name(data, pos):
 labels = []
 end = 0
 size = 0
 for _ in range(24):
  n = data[pos]
  if n == 0:
   return (b'.'.join(labels).lower(), end or pos + 1)
  if n & 192 == 192:
   ptr = (n & 63) << 8 | data[pos + 1]
   if ptr < 12 or ptr >= pos:
    raise ValueError()
   end = end or pos + 2
   pos = ptr
  else:
   size += 1 + n
   if n > 63 or size > 254:
    raise ValueError()
   labels.append(data[pos + 1:pos + 1 + n])
   pos += 1 + n
 raise ValueError()
def _txt(data):
 fields = {}
 pos = 0
 while pos < len(data):
  end = pos + 1 + data[pos]
  if end > len(data):
   raise ValueError()
  pair = data[pos + 1:end].split(b'=', 1)
  if len(pair) == 2 and pair[0] in (b'uid', b'name', b'version', b'type'):
   fields[pair[0]] = pair[1]
  pos = end
 return fields
def _mdns(data, ip):
 if len(data) < 12 or data[:2] != _PTR[:2]:
  return None
 flags, qd, an, ns, ar = struct.unpack_from('>HHHHH', data, 2)
 if flags & 64015 != 32768 or qd > 1 or an + ns + ar > 12:
  return None
 pos = 12
 if qd:
  question, pos = _name(data, pos)
  if question != _SERVICE or data[pos:pos + 4] != _PTR[-4:]:
   return None
  pos += 4
 instance = None
 records = {}
 for _ in range(an + ns + ar):
  owner, pos = _name(data, pos)
  if pos + 10 > len(data):
   return None
  kind, cls, ttl, length = struct.unpack_from('>HHIH', data, pos)
  pos += 10
  end = pos + length
  if end > len(data):
   return None
  if ttl and cls & 32767 == 1:
   if kind == 12 and owner == _SERVICE:
    instance, tail = _name(data, pos)
    if tail != end or not instance.endswith(b'.' + _SERVICE):
     return None
   elif kind == 33 and length > 6 and (struct.unpack_from('>H', data, pos + 4)[0] == 8000):
    host, tail = _name(data, pos + 6)
    if tail != end:
     return None
    records[owner, 33] = host
   elif kind == 16:
    records[owner, 16] = data[pos:end]
   elif kind == 1 and length == 4:
    records[owner, 1] = int.from_bytes(data[pos:end], 'big')
  pos = end
 host = records.get((instance, 33))
 if not host or records.get((host, 1)) != _ipv4(ip):
  return None
 txt = _txt(records.get((instance, 16), b''))
 if txt.get(b'version') == b'1' and txt.get(b'type') == b'4':
  return (txt.get(b'uid', b''), txt.get(b'name', b''))
 return None
def _decode(data, peer):
 ip, port = peer
 if port == _UDP_PORT and data.startswith(_UDP_PREFIX):
  addr, uid, name = data[len(_UDP_PREFIX):].split(b' ', 2)
  if addr != ip.encode():
   return None
 elif port == _MDNS[1]:
  fields = _mdns(data, ip)
  if not fields:
   return None
  uid, name = fields
 else:
  return None
 if not (12 <= len(uid) <= 32 and 1 <= len(name) <= 32):
  return None
 uid = uid.decode().lower()
 if any((c not in '0123456789abcdef' for c in uid)) or any((c < 32 or c == 127 for c in name)):
  return None
 return {'uid': uid, 'name': name.decode(), 'ip': ip, 'port': 8000, 'type': 4, 'version': 1}
async def discover(ip, mask):
 stations = {}
 sock = None
 try:
  addr = _ipv4(ip)
  bits = _ipv4(mask)
  net = addr & bits
  last = net | bits ^ 4294967295
  hosts = last - net
  if not bits or hosts & hosts + 1 or (not net < addr < last) or (addr >> 24 in (0, 127)) or (addr >> 24 >= 224):
   return []
  broadcast = '.'.join((str(n) for n in last.to_bytes(4, 'big')))
  sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
  sock.setblocking(False)
  sock.bind((ip, 0))
  poller = select.poll()
  poller.register(sock, select.POLLIN)
  try:
   sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
  except (AttributeError, OSError):
   pass
  udp = (broadcast, _UDP_PORT)
  limited = ('255.255.255.255', _UDP_PORT)
  queries = ((0, _UDP_QUERY, udp), (175, _PTR, _MDNS), (500, _UDP_QUERY, limited), (800, _UDP_QUERY, udp), (975, _PTR, _MDNS))
  udp_seen = False
  start = ticks_ms()
  sent = 0
  while len(stations) < _MAX_RESULTS:
   elapsed = ticks_diff(ticks_ms(), start)
   if elapsed >= 1600:
    break
   if sent < len(queries) and elapsed >= queries[sent][0]:
    _, query, dest = queries[sent]
    if dest != limited or not udp_seen:
     try:
      sock.sendto(query, dest)
     except OSError:
      pass
    sent += 1
   for _ in range(6):
    ready = poller.poll(0)
    if not ready or not ready[0][1] & select.POLLIN:
     break
    try:
     data, peer = sock.recvfrom(1024)
    except OSError:
     break
    if not data:
     return list(stations.values())
    if peer[0] != ip and net < _ipv4(peer[0]) < last:
     try:
      station = _decode(data, peer)
     except (IndexError, ValueError):
      continue
     if station:
      if peer[1] == _UDP_PORT:
       udp_seen = True
      stations[station['uid']] = station
      if len(stations) == _MAX_RESULTS:
       break
   await sleep_ms(25)
 except (OSError, ValueError, MemoryError):
  pass
 finally:
  if sock:
   sock.close()
 return list(stations.values())
