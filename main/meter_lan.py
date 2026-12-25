import json
import select
import socket
try:
 import uasyncio as asyncio
 from time import ticks_ms, ticks_diff
 from uasyncio import sleep_ms
except ImportError:
 import asyncio
 import time
 async def sleep_ms(ms):
  await asyncio.sleep(ms / 1000)
 def ticks_ms():
  return int(time.monotonic() * 1000)
 def ticks_diff(a, b):
  return a - b
_PORT = 48801
_QUERY = b'VILMIO-METER/1?'
_REPLY = b'VILMIO-METER/1 '
_TIMEOUT = 1400
_MAX_FOUND = 10
def _ipv4(ip):
 if not isinstance(ip, str) or not 7 <= len(ip) <= 15:
  raise ValueError()
 parts = ip.split('.')
 if len(parts) != 4:
  raise ValueError()
 value = 0
 for part in parts:
  n = int(part)
  if not 0 <= n <= 255 or str(n) != part:
   raise ValueError()
  value = value << 8 | n
 return value
def local_ip(ip):
 try:
  n = _ipv4(ip)
  return n >> 24 == 10 or n >> 20 == 2753 or n >> 16 == 49320
 except ValueError:
  return False
def _network(wifi):
 if not wifi.isConnected():
  raise OSError()
 ip, mask = wifi.wlan_sta.ifconfig()[:2]
 addr, bits = (_ipv4(ip), _ipv4(mask))
 hosts = bits ^ 4294967295
 base = addr & bits
 if not local_ip(ip) or not bits or hosts & hosts + 1 or (not base < addr < base + hosts):
  raise OSError()
 return (ip, base, base + hosts)
def _peer(ip, net):
 own, first, last = net
 return ip != own and local_ip(ip) and (first < _ipv4(ip) < last)
def _valid_id(uid):
 return isinstance(uid, str) and 4 <= len(uid) <= 22 and (uid == uid.strip()) and all((ord(c) >= 32 and ord(c) != 127 for c in uid))
async def respond(wifi, setting, wattmeter):
 while True:
  sock = None
  try:
   net = _network(wifi)
   sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
   sock.setblocking(False)
   sock.bind(('0.0.0.0', _PORT))
   poller = select.poll()
   poller.register(sock, select.POLLIN)
   while True:
    for _ in range(10):
     await sleep_ms(100)
     if poller.poll(0):
      break
    else:
     if _network(wifi) != net:
      break
     continue
    data, peer = sock.recvfrom(len(_QUERY) + 1)
    if not data or _network(wifi) != net:
     break
    uid = setting.config.get('ID')
    if data == _QUERY and _peer(peer[0], net) and _valid_id(uid):
     sock.sendto(_REPLY + uid.encode(), peer)
  except (OSError, ValueError, MemoryError):
   pass
  finally:
   if sock is not None:
    sock.close()
  await sleep_ms(1000)
async def discover(wifi):
 net = _network(wifi)
 dest = '.'.join((str(n) for n in net[2].to_bytes(4, 'big')))
 found = {}
 sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
 try:
  sock.setblocking(False)
  sock.bind((net[0], 0))
  if hasattr(socket, 'SO_BROADCAST'):
   sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
  poller = select.poll()
  poller.register(sock, select.POLLIN)
  start = ticks_ms()
  sent = 0
  while len(found) < _MAX_FOUND:
   elapsed = ticks_diff(ticks_ms(), start)
   if elapsed >= _TIMEOUT:
    break
   if sent < 2 and elapsed >= sent * (_TIMEOUT // 2):
    sock.sendto(_QUERY, (dest, _PORT))
    sent += 1
   if poller.poll(0):
    data, (ip, port) = sock.recvfrom(112)
    if not data:
     break
    if port == _PORT and data.startswith(_REPLY) and _peer(ip, net):
     try:
      uid = data[len(_REPLY):].decode()
     except ValueError:
      uid = None
     if _valid_id(uid) and ip not in found.values() and (uid not in found):
      found[uid] = ip
   await sleep_ms(25)
 finally:
  sock.close()
 if _network(wifi) != net:
  raise OSError()
 return [{'id': uid, 'ip': ip} for uid, ip in found.items()]
async def _http(ip, path, limit):
 reader, writer = await asyncio.open_connection(ip, 8000)
 try:
  writer.write('GET /{} HTTP/1.0\r\nHost: {}:8000\r\nConnection: close\r\n\r\n'.format(path, ip).encode())
  await writer.drain()
  raw = b''
  while b'\r\n\r\n' not in raw:
   chunk = await reader.read(192)
   if not chunk or len(raw) >= 768:
    raise OSError()
   raw += chunk
  headers, rest = raw.split(b'\r\n\r\n', 1)
  if len(headers) > 768 or not headers.startswith((b'HTTP/1.0 200 ', b'HTTP/1.1 200 ')):
   raise OSError()
  body = bytearray(rest)
  while len(body) <= limit:
   chunk = await reader.read(256)
   if not chunk:
    data = json.loads(body)
    if isinstance(data, dict):
     return data
    break
   body.extend(chunk)
  raise OSError()
 finally:
  writer.close()
  await writer.wait_closed()
async def _get(wifi, ip, path, limit):
 if not _peer(ip, _network(wifi)):
  raise ValueError()
 try:
  if hasattr(asyncio, 'wait_for_ms'):
   return await asyncio.wait_for_ms(_http(ip, path, limit), _TIMEOUT)
  return await asyncio.wait_for(_http(ip, path, limit), _TIMEOUT / 1000)
 except (asyncio.TimeoutError, ValueError, TypeError):
  raise OSError()
async def identify(wifi, ip):
 info = await _get(wifi, ip, 'getEspID', 256)
 value = info.get('ID')
 if info.get('IP') == ip and isinstance(value, str):
  parts = value.split(':', 1)
  if len(parts) == 2 and parts[0].strip().lower() in ('wattmeter', 'iotmeter'):
   uid = parts[1].strip()
   if _valid_id(uid):
    return {'id': uid, 'ip': ip}
 raise OSError()
async def measure(wifi, meter):
 try:
  data = await _get(wifi, meter['ip'], 'updateData?meter=1', 4096)
  uid = data.get('ID')
  if type(uid) not in (str, int) or not _valid_id(meter['id']) or str(uid) != meter['id']:
   return None
  watts = 0
  for key in ('P1', 'P2', 'P3'):
   n = data.get(key)
   if type(n) is not int or not -32768 <= n <= 65535:
    return None
   watts += n - 65536 if n > 32767 else n
  return watts
 except (KeyError, OSError, ValueError, TypeError, MemoryError):
  return None
