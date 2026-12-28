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
def _aQ(obj, more=()):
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
     for piece in _aQ(value):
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
    for piece in _aQ(value):
     yield piece
   else:
    yield json.dumps(value)
  yield ']'
 else:
  yield json.dumps(obj)
def _cv():
 try:
  return sum((heap[1] for heap in idf_heap_info(HEAP_DATA)))
 except Exception:
  return 8000
def _aR():
 try:
  if sys.implementation.version >= (1, 21):
   return gc.mem_free() - max((heap[2] for heap in idf_heap_info(HEAP_DATA)))
 except Exception:
  pass
 return 6000
class _dR:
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
_bi = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for')
_dd = 'web:'
class _aL:
 def __init__(self, wlan, wattmeter, evse, _ev, _ek, setting):
  self._ev = _ev
  self._ek = _ek
  self.wifi_manager = wlan
  self._cg = self.wifi_manager.getIp()
  self.wattmeter = wattmeter
  self.evse = evse
  self.port = 8000
  self._cG = dict()
  self.setting = setting
  self.home = None
  self._ey = [('/', self._ft('main')), ('/datatable', self._ft('datatable')), ('/overview', self._ft('overview')), ('/updateWificlient', self._fv('update_wificlient')), ('/updateSetting', self._ar), ('/updateData', self._bG), ('/homeConfig', self._by), ('/meterDiscovery', self._Z), ('/meterReadings', self._ap), ('/updateEvse', self._bH), ('/evseConfig', self._bu), ('/evseDiscovery', self.evse_discovery), ('/settings', self._ft('settings')), ('/powerChart', self._ft('powerChart')), ('/energyChart', self._ft('energyChart')), ('/getEspID', self._cd), ('/modbusRW', self._fv('modbus_rw')), ('/diag', self.diag)]
  self.mark = None
  self._aA = None
  self.app = picoweb.WebApp(None, self._ey)
  self.app.parse_headers = self._di
  self._install_request_timeout()
  self.active = 0
 def _di(self, reader):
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
  if not _bi:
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
 def _fB(self, name):
  if self.mark is not None:
   self.mark(name)
 def _fw(self):
  if self.active == 0:
   return True
  if self.active >= 2:
   return False
  if _cv() >= 8000 and _aR() >= 6000:
   return True
  collect()
  return _cv() >= 8000 and _aR() >= 6000
 async def _dW(self, stream):
  try:
   self._fB(b'web')
   collect()
   await self.app._handle(stream, stream)
  except Exception as e:
   pass
  finally:
   self.active -= 1
   self._fB(b'web end')
   try:
    await stream.aclose()
   except Exception:
    pass
 def _dY(self):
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
    if self.active < 2 and poller.poll(0) and self._fw():
     conn = sock.accept()[0]
     conn.setblocking(False)
     asyncio.create_task(self._dW(_dR(asyncio.StreamReader(conn))))
     self.active += 1
   except Exception as e:
    if conn is not None:
     conn.close()
   conn = None
   await asyncio.sleep_ms(20)
 def _ft(self, name):
  def show(req, resp):
   self._fB(b'w-page')
   collect()
   yield from picoweb.start_response(resp)
   yield from self.app.render_template(resp, name + '.html', () if name in ('main', 'overview') else (req,))
  return show
 def _fv(self, name):
  def show(req, resp):
   self._fB(b'w-rare')
   yield from getattr(load('web_rare'), name)(self, req, resp)
  return show
 def _bG(self, req, resp):
  self._fB(b'w-data')
  collect()
  _cG = {}
  if req.method == 'POST':
   i = await self._cP(req)
   if i is not None and 'relay' in i:
    if self.wattmeter._G():
     _cG = {'process': 1}
    else:
     _cG = {'process': 0}
   elif i is not None and 'time' in i:
    try:
     t = i['time']
     rtc = RTC()
     rtc.datetime((int(t[2]), int(t[1]), int(t[0]), 0, int(t[3]), int(t[4]), int(t[5]), 0))
     self.wattmeter._aF = time()
     self.wattmeter._cU = True
     _cG = {'process': 'OK'}
    except Exception:
     _cG = {'process': 0}
   yield from picoweb.jsonify(resp, _cG)
  else:
   if getattr(req, 'qs', '') == 'meter=1':
    values = self.wattmeter._bV.data
    yield from picoweb.jsonify(resp, {k: values.get(k) for k in ('ID', 'P1', 'P2', 'P3')})
    return
   _bs = int(self.setting.config['chargeMode'])
   self.wattmeter._bV.data['chargeMode'] = _bs
   yield from picoweb.start_response(resp, 'application/json')
   yield from self._br(resp, self.wattmeter._bV.data)
 def _fk(self):
  self._fB(b'w-home')
  if self.home is None:
   collect()
   from main import home, meter_lan
   self.home = home.Home(self.wifi_manager, self.setting, meter_lan)
  return self.home
 def _bP(self, resp, data):
  yield from picoweb.start_response(resp, 'application/json', headers='Cache-Control: no-store\r\n')
  yield from self._br(resp, data)
 def _by(self, req, resp):
  home = self._fk()
  data = {'error': 'invalid'}
  if req.method == 'GET':
   data = {'config': home.config}
  elif req.method == 'POST' and self._dj(req):
   from main.home import _bK
   body = (yield from self._cP(req, _bK))
   if body is not None:
    data = (yield from home.save(body))
  yield from self._bP(resp, data)
 def _Z(self, req, resp):
  home = self._fk()
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from home.discover())
  elif req.method == 'POST' and self._dj(req):
   body = (yield from self._cP(req, 128))
   if body is not None:
    data = (yield from home.discover(body))
  yield from self._bP(resp, data)
 def _ap(self, req, resp):
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from self._fk()._dH())
  yield from self._bP(resp, data)
 def _bH(self, req, resp):
  self._fB(b'w-evse')
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._br(resp, self.evse.snapshot())
 def _bu(self, req, resp):
  self._fB(b'w-evcfg')
  collect()
  stations = self.evse.stations()
  data = {'process': False, 'error': 'invalid'}
  if req.method == 'GET':
   data = stations.config()
  elif req.method == 'POST' and self._dj(req):
   body = await self._cP(req, 3072)
   if body is not None:
    data = await stations.save(body)
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._br(resp, data)
 def evse_discovery(self, req, resp):
  self._fB(b'w-evfnd')
  collect()
  stations = self.evse.stations()
  data = {'stations': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = await stations.search()
  elif req.method == 'POST' and self._dj(req):
   body = await self._cP(req)
   if body is not None:
    data = await stations.search(body)
  yield from self._bP(resp, data)
 def _dj(self, req):
  return req.headers.get(b'content-type', b'').lower().split(b';', 1)[0].strip() == b'application/json'
 def _ar(self, req, resp):
  self._fB(b'w-set')
  collect()
  if req.method == 'POST':
   _cG = {'process': False}
   i = await self._cP(req)
   if i is not None and 'variable' in i and ('value' in i):
    _cG = {'process': self.setting.handle_configure(i['variable'], i['value'])}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cG))
  else:
   yield from picoweb.start_response(resp, 'application/json')
   yield from self._br(resp, self.setting.config, self.setting._el())
 def _cd(self, req, resp):
  ip = '192.168.4.1'
  try:
   if self.wifi_manager.wlan_sta.isconnected():
    ip = self.wifi_manager.wlan_sta.ifconfig()[0]
  except Exception:
   pass
  _cG = {'ID': ' Wattmeter: {}'.format(self.setting.config['ID']), 'IP': ip}
  yield from picoweb.start_response(resp, 'application/json')
  yield from resp.awrite(json.dumps(_cG))
 def _br(self, resp, obj, more=()):
  chunk = ''
  for piece in _aQ(obj, more):
   chunk += piece
   if len(chunk) >= 256:
    yield from resp.awrite(chunk)
    chunk = ''
  if chunk:
   yield from resp.awrite(chunk)
 def diag(self, req, resp):
  self._fB(b'w-diag')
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
  if self._aA is not None:
   try:
    info.update(self._aA())
   except Exception as e:
    info['diag_error'] = str(e)
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._br(resp, info)
 def _cP(self, req, _dD=1024):
  try:
   size = int(req.headers.get(b'content-length', 0))
  except Exception:
   size = 0
  if size <= 0 or size > _dD:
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
 async def _aH(self):
  try:
   if _bi:
    import ulogging
    self.app.log = ulogging.getLogger('picoweb')
    self.app.debug = 0
    self.app.init()
    await self._serve(self._dY())
   self.app.run(debug=False, host='', port=self.port)
   while True:
    await asyncio.sleep(100)
  except Exception as e:
   reset()
