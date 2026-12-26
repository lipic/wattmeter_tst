import picoweb
from machine import reset, RTC
from time import time, ticks_ms, ticks_diff
import ujson as json
import gc
import sys
from gc import collect
import uasyncio as asyncio
from main.ondemand import load
try:
 from esp32 import idf_heap_info, HEAP_DATA
except ImportError:
 idf_heap_info = None
collect()
def _aP(obj, more=()):
 if isinstance(obj, dict):
  first = '{'
  for part in (obj, more):
   for key in part:
    yield first
    first = ','
    yield json.dumps(key)
    yield ':'
    value = part[key]
    if value and isinstance(value, (dict, list, tuple)):
     for piece in _aP(value):
      yield piece
    else:
     yield json.dumps(value)
  yield ('}' if first == ',' else '{}')
 elif isinstance(obj, (list, tuple)):
  yield '['
  for i in range(len(obj)):
   if i:
    yield ','
   value = obj[i]
   if value and isinstance(value, (dict, list, tuple)):
    for piece in _aP(value):
     yield piece
   else:
    yield json.dumps(value)
  yield ']'
 else:
  yield json.dumps(obj)
def _cu():
 try:
  return sum((heap[1] for heap in idf_heap_info(HEAP_DATA)))
 except Exception:
  return 8000
def _aQ():
 try:
  if sys.implementation.version >= (1, 21):
   return gc.mem_free() - max((heap[2] for heap in idf_heap_info(HEAP_DATA)))
 except Exception:
  pass
 return 6000
class _dQ:
 def __init__(self, stream):
  self._stream = stream
 def _wait(self, operation):
  return asyncio.wait_for(operation, 10)
 def readline(self):
  return self._wait(self._stream.readline())
 def readexactly(self, n):
  return self._wait(self._stream.readexactly(n))
 async def awrite(self, buf, off=0, sz=-1):
  if off or sz != -1:
   buf = memoryview(buf)[off:len(buf) if sz == -1 else off + sz]
  self._stream.write(buf)
  if self._stream.out_buf:
   await self._wait(self._stream.drain())
  else:
   await asyncio.sleep_ms(0)
 awritestr = awrite
 def aclose(self):
  return self._stream.wait_closed()
_bh = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for')
_dc = 'web:'
class _aK:
 def __init__(self, wlan, wattmeter, evse, _eu, _ej, setting):
  self._eu = _eu
  self._ej = _ej
  self.wifi_manager = wlan
  self._cf = self.wifi_manager.getIp()
  self.wattmeter = wattmeter
  self.evse = evse
  self.port = 8000
  self._cF = dict()
  self.setting = setting
  self.home = None
  self._ex = [('/', self._fs('main')), ('/datatable', self._fs('datatable')), ('/overview', self._fs('overview')), ('/updateWificlient', self._fu('update_wificlient')), ('/updateSetting', self._aq), ('/updateData', self._bF), ('/homeConfig', self._bx), ('/meterDiscovery', self._Y), ('/meterReadings', self._ao), ('/updateEvse', self._bG), ('/evseConfig', self._bt), ('/evseDiscovery', self.evse_discovery), ('/settings', self._fs('settings')), ('/powerChart', self._fs('powerChart')), ('/energyChart', self._fs('energyChart')), ('/getEspID', self._cc), ('/modbusRW', self._fu('modbus_rw')), ('/diag', self.diag)]
  self.mark = None
  self._az = None
  self.app = picoweb.WebApp(None, self._ex)
  self.app.parse_headers = self._dh
  self._install_request_timeout()
  self.active = 0
 def _dh(self, reader):
  headers = {}
  while True:
   line = (yield from reader.readline())
   if line == b'\r\n':
    return headers
   key, value = line.split(b':', 1)
   key = key.lower()
   if key in (b'content-type', b'content-length'):
    headers[key] = value.strip()
 def _install_request_timeout(self):
  if hasattr(self.app, '_handle_conn'):
   return
  if not _bh:
   return
  original = self.app._handle
  def guarded(reader, writer):
   try:
    yield from asyncio.wait_for(original(reader, writer), 30)
   except Exception as e:
    pass
   finally:
    try:
     yield from writer.aclose()
    except Exception:
     pass
  self.app._handle = guarded
 def _fA(self, name):
  if self.mark is not None:
   self.mark(name)
 def _fv(self):
  if self.active == 0:
   return True
  if self.active >= 2:
   return False
  if _cu() >= 8000 and _aQ() >= 6000:
   return True
  collect()
  return _cu() >= 8000 and _aQ() >= 6000
 async def _dV(self, stream):
  try:
   self._fA(b'web')
   collect()
   await self.app._handle(stream, stream)
  except Exception as e:
   pass
  finally:
   self.active -= 1
   self._fA(b'web end')
   try:
    await stream.aclose()
   except Exception:
    pass
 def _dX(self):
  import socket
  sock = socket.socket()
  sock.setblocking(False)
  sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
  sock.bind(socket.getaddrinfo('0.0.0.0', self.port)[0][-1])
  sock.listen(1)
  return sock
 async def _serve(self, sock):
  from select import poll, POLLIN
  poller = poll()
  poller.register(sock, POLLIN)
  while True:
   conn = None
   try:
    if self.active < 2 and poller.poll(0) and self._fv():
     conn = sock.accept()[0]
     conn.setblocking(False)
     asyncio.create_task(self._dV(_dQ(asyncio.StreamReader(conn))))
     self.active += 1
   except Exception as e:
    if conn is not None:
     conn.close()
   conn = None
   await asyncio.sleep_ms(20)
 def _fs(self, name):
  def show(req, resp):
   self._fA(b'w-page')
   collect()
   yield from picoweb.start_response(resp)
   yield from self.app.render_template(resp, name + '.html', () if name in ('main', 'overview') else (req,))
  return show
 def _fu(self, name):
  def show(req, resp):
   self._fA(b'w-rare')
   yield from getattr(load('web_rare'), name)(self, req, resp)
  return show
 def _bF(self, req, resp):
  self._fA(b'w-data')
  collect()
  _cF = {}
  if req.method == 'POST':
   i = await self._cO(req)
   if i is not None and 'relay' in i:
    if self.wattmeter._G():
     _cF = {'process': 1}
    else:
     _cF = {'process': 0}
   elif i is not None and 'time' in i:
    try:
     t = i['time']
     rtc = RTC()
     rtc.datetime((int(t[2]), int(t[1]), int(t[0]), 0, int(t[3]), int(t[4]), int(t[5]), 0))
     self.wattmeter._aE = time()
     self.wattmeter._cT = True
     _cF = {'process': 'OK'}
    except Exception:
     _cF = {'process': 0}
   yield from picoweb.jsonify(resp, _cF)
  else:
   if getattr(req, 'qs', '') == 'meter=1':
    values = self.wattmeter._bU.data
    yield from picoweb.jsonify(resp, {k: values.get(k) for k in ('ID', 'P1', 'P2', 'P3')})
    return
   _br = int(self.setting.config['chargeMode'])
   self.wattmeter._bU.data['chargeMode'] = _br
   yield from picoweb.start_response(resp, 'application/json')
   yield from self._bq(resp, self.wattmeter._bU.data)
 def _fj(self):
  self._fA(b'w-home')
  if self.home is None:
   collect()
   from main import home, meter_lan
   self.home = home.Home(self.wifi_manager, self.setting, meter_lan)
  return self.home
 def _bO(self, resp, data):
  yield from picoweb.start_response(resp, 'application/json', headers='Cache-Control: no-store\r\n')
  yield from self._bq(resp, data)
 def _bx(self, req, resp):
  home = self._fj()
  data = {'error': 'invalid'}
  if req.method == 'GET':
   data = {'config': home.config}
  elif req.method == 'POST' and self._di(req):
   from main.home import _bJ
   body = (yield from self._cO(req, _bJ))
   if body is not None:
    data = (yield from home.save(body))
  yield from self._bO(resp, data)
 def _Y(self, req, resp):
  home = self._fj()
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from home.discover())
  elif req.method == 'POST' and self._di(req):
   body = (yield from self._cO(req, 128))
   if body is not None:
    data = (yield from home.discover(body))
  yield from self._bO(resp, data)
 def _ao(self, req, resp):
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from self._fj()._dG())
  yield from self._bO(resp, data)
 def _bG(self, req, resp):
  self._fA(b'w-evse')
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._bq(resp, self.evse.snapshot())
 def _bt(self, req, resp):
  self._fA(b'w-evcfg')
  collect()
  stations = self.evse.stations()
  data = {'process': False, 'error': 'invalid'}
  if req.method == 'GET':
   data = stations.config()
  elif req.method == 'POST' and self._di(req):
   body = await self._cO(req, 3072)
   if body is not None:
    data = await stations.save(body)
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._bq(resp, data)
 def evse_discovery(self, req, resp):
  self._fA(b'w-evfnd')
  collect()
  stations = self.evse.stations()
  data = {'stations': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = await stations.search()
  elif req.method == 'POST' and self._di(req):
   body = await self._cO(req)
   if body is not None:
    data = await stations.search(body)
  yield from self._bO(resp, data)
 def _di(self, req):
  return req.headers.get(b'content-type', b'').lower().split(b';', 1)[0].strip() == b'application/json'
 def _aq(self, req, resp):
  self._fA(b'w-set')
  collect()
  if req.method == 'POST':
   _cF = {'process': False}
   i = await self._cO(req)
   if i is not None and 'variable' in i and ('value' in i):
    _cF = {'process': self.setting.handle_configure(i['variable'], i['value'])}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cF))
  else:
   yield from picoweb.start_response(resp, 'application/json')
   yield from self._bq(resp, self.setting.config, self.setting._ek())
 def _cc(self, req, resp):
  ip = '192.168.4.1'
  try:
   if self.wifi_manager.wlan_sta.isconnected():
    ip = self.wifi_manager.wlan_sta.ifconfig()[0]
  except Exception:
   pass
  _cF = {'ID': ' Wattmeter: {}'.format(self.setting.config['ID']), 'IP': ip}
  yield from picoweb.start_response(resp, 'application/json')
  yield from resp.awrite(json.dumps(_cF))
 def _bq(self, resp, obj, more=()):
  chunk = ''
  for piece in _aP(obj, more):
   chunk += piece
   if len(chunk) >= 256:
    yield from resp.awrite(chunk)
    chunk = ''
  if chunk:
   yield from resp.awrite(chunk)
 def diag(self, req, resp):
  self._fA(b'w-diag')
  collect()
  info = {'version': self.setting.config.get('txt,ACTUAL SW VERSION'), 'mem_free': gc.mem_free(), 'mem_alloc': gc.mem_alloc()}
  try:
   import esp32
   heap = esp32.idf_heap_info(esp32.HEAP_DATA)
   info['idf_free'] = sum((h[1] for h in heap))
   info['idf_largest'] = max((h[2] for h in heap))
   info['idf_min'] = sum((h[3] for h in heap))
  except Exception:
   pass
  if self._az is not None:
   try:
    info.update(self._az())
   except Exception as e:
    info['diag_error'] = str(e)
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._bq(resp, info)
 def _cO(self, req, _dC=1024):
  try:
   size = int(req.headers.get(b'content-length', 0))
  except Exception:
   size = 0
  if size <= 0 or size > _dC:
   return None
  try:
   body = (yield from req.reader.readexactly(size))
   body = body.decode()
  except Exception:
   return None
  data = None
  try:
   data = json.loads(body)
  except Exception:
   try:
    req.qs = body
    req.parse_qs()
    for key in req.form:
     data = json.loads(key)
     break
   except Exception:
    data = None
  return data if isinstance(data, dict) else None
 async def _aG(self):
  try:
   if _bh:
    import ulogging
    self.app.log = ulogging.getLogger('picoweb')
    self.app.debug = 0
    self.app.init()
    await self._serve(self._dX())
   self.app.run(debug=False, host='', port=self.port)
   while True:
    await asyncio.sleep(100)
  except Exception as e:
   reset()
