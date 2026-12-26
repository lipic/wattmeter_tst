import picoweb
from machine import reset, RTC
from time import time, ticks_ms, ticks_diff
import ujson as json
import gc
from gc import collect
from collections import OrderedDict
import uasyncio as asyncio
try:
 from esp32 import idf_heap_info, HEAP_DATA
except ImportError:
 idf_heap_info = None
collect()
def _aR(obj):
 if isinstance(obj, dict):
  yield '{'
  first = True
  for key in list(obj.keys()):
   if not first:
    yield ','
   first = False
   yield json.dumps(key)
   yield ':'
   for piece in _aR(obj.get(key)):
    yield piece
  yield '}'
 elif isinstance(obj, (list, tuple)):
  yield '['
  for i in range(len(obj)):
   if i:
    yield ','
   for piece in _aR(obj[i]):
    yield piece
  yield ']'
 else:
  yield json.dumps(obj)
def _cv():
 try:
  return sum((heap[1] for heap in idf_heap_info(HEAP_DATA)))
 except Exception:
  return 8000
class _dT:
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
_dg = 'web:'
class _aM:
 def __init__(self, wlan, wattmeter, evse, _ew, _el, setting):
  self._ew = _ew
  self._el = _el
  self.wifi_manager = wlan
  self._cg = self.wifi_manager.getIp()
  self.wattmeter = wattmeter
  self.evse = evse
  self.port = 8000
  self._cI = dict()
  self.setting = setting
  self.home = None
  self._ez = [('/', self._fs('main')), ('/datatable', self._fs('datatable')), ('/overview', self._fs('overview')), ('/updateWificlient', self._I), ('/updateSetting', self._as), ('/updateData', self._bG), ('/homeConfig', self._by), ('/meterDiscovery', self._aa), ('/meterReadings', self._aq), ('/updateEvse', self._bH), ('/evseConfig', self._bu), ('/evseDiscovery', self.evse_discovery), ('/settings', self._fs('settings')), ('/powerChart', self._fs('powerChart')), ('/energyChart', self._fs('energyChart')), ('/getEspID', self._cd), ('/modbusRW', self._cQ), ('/diag', self.diag)]
  self.mark = None
  self._aB = None
  self.app = picoweb.WebApp(None, self._ez)
  self._e()
  self.active = 0
 def _e(self):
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
 def _fA(self, name):
  if self.mark is not None:
   self.mark(name)
 def _fu(self):
  if self.active == 0:
   return True
  if self.active >= 2:
   return False
  if _cv() >= 8000:
   return True
  collect()
  return _cv() >= 8000
 async def _dY(self, stream):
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
 def _ea(self):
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
    if self.active < 2 and poller.poll(0) and self._fu():
     conn = sock.accept()[0]
     conn.setblocking(False)
     asyncio.create_task(self._dY(_dT(asyncio.StreamReader(conn))))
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
 def _cQ(self, req, resp):
  collect()
  if req.method == 'POST':
   _cI = {'process': 0, 'value': 'Bad request'}
   i = await self._cS(req)
   try:
    reg = int(i['reg'])
    _id = int(i['id'])
    data = int(i.get('value', 0))
    req_type = i['type']
   except Exception:
    req_type = None
   if req_type is not None:
    try:
     done = None
     if req_type == 'read':
      if _id == 0:
       async with self._ew as w:
        done = await w.readWattmeterRegister(reg, 1)
      else:
       async with self._el as e:
        done = await e.readEvseRegister(reg, 1, _id)
     elif req_type == 'write':
      if _id == 0:
       async with self._ew as w:
        done = await w.writeWattmeterRegister(reg, [data])
      else:
       async with self._el as e:
        done = await e.writeEvseRegister(reg, [data], _id)
     if done is not None:
      _cI = {'process': 1, 'value': int(done[0] << 8 | done[1])}
     elif req_type in ('read', 'write'):
      _cI = {'process': 0, 'value': 'Error during {} register'.format('reading' if req_type == 'read' else 'writing')}
    except Exception as e:
     _cI = {'process': 0, 'value': str(e)}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cI))
 def _bG(self, req, resp):
  self._fA(b'w-data')
  collect()
  _cI = {}
  if req.method == 'POST':
   i = await self._cS(req)
   if i is not None and 'relay' in i:
    if self.wattmeter._H():
     _cI = {'process': 1}
    else:
     _cI = {'process': 0}
   elif i is not None and 'time' in i:
    try:
     t = i['time']
     rtc = RTC()
     rtc.datetime((int(t[2]), int(t[1]), int(t[0]), 0, int(t[3]), int(t[4]), int(t[5]), 0))
     self.wattmeter._aG = time()
     self.wattmeter._cX = True
     _cI = {'process': 'OK'}
    except Exception:
     _cI = {'process': 0}
   yield from picoweb.jsonify(resp, _cI)
  else:
   if getattr(req, 'qs', '') == 'meter=1':
    values = self.wattmeter._bV.data
    yield from picoweb.jsonify(resp, {k: values.get(k) for k in ('ID', 'P1', 'P2', 'P3')})
    return
   _bs = int(self.setting.config['chargeMode'])
   self.wattmeter._bV.data['chargeMode'] = _bs
   yield from picoweb.start_response(resp, 'application/json')
   yield from self._br(resp, self.wattmeter._bV.data)
 def _fj(self):
  self._fA(b'w-home')
  if self.home is None:
   collect()
   from main import home, meter_lan
   self.home = home.Home(self.wifi_manager, self.setting, meter_lan)
  return self.home
 def _bP(self, resp, data):
  yield from picoweb.start_response(resp, 'application/json', headers='Cache-Control: no-store\r\n')
  yield from self._br(resp, data)
 def _by(self, req, resp):
  home = self._fj()
  data = {'error': 'invalid'}
  if req.method == 'GET':
   data = {'config': home.config}
  elif req.method == 'POST' and self._dl(req):
   from main.home import _bK
   body = (yield from self._cS(req, _bK))
   if body is not None:
    data = (yield from home.save(body))
  yield from self._bP(resp, data)
 def _aa(self, req, resp):
  home = self._fj()
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from home.discover())
  elif req.method == 'POST' and self._dl(req):
   body = (yield from self._cS(req, 128))
   if body is not None:
    data = (yield from home.discover(body))
  yield from self._bP(resp, data)
 def _aq(self, req, resp):
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from self._fj()._dK())
  yield from self._bP(resp, data)
 def _bH(self, req, resp):
  self._fA(b'w-evse')
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._br(resp, self.evse.snapshot())
 def _bu(self, req, resp):
  self._fA(b'w-evcfg')
  collect()
  stations = self.evse.stations()
  data = {'process': False, 'error': 'invalid'}
  if req.method == 'GET':
   data = stations.config()
  elif req.method == 'POST' and self._dl(req):
   body = await self._cS(req, 3072)
   if body is not None:
    data = await stations.save(body)
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._br(resp, data)
 def evse_discovery(self, req, resp):
  self._fA(b'w-evfnd')
  collect()
  stations = self.evse.stations()
  data = {'stations': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = await stations.search()
  elif req.method == 'POST' and self._dl(req):
   body = await self._cS(req)
   if body is not None:
    data = await stations.search(body)
  yield from self._bP(resp, data)
 def _dl(self, req):
  for key in req.headers:
   if key.lower() == b'content-type':
    return req.headers[key].lower().split(b';', 1)[0].strip() == b'application/json'
  return False
 def _I(self, req, resp):
  collect()
  if req.method == 'POST':
   _cI = {}
   i = await self._cS(req)
   if i is None or not i.get('ssid'):
    yield from picoweb.jsonify(resp, {'process': 0, 'ip': self._cg})
    return
   if i['ssid'] == 'no_wifi':
    with open('wifi.dat', 'w') as f:
     f.write('')
    reset()
   else:
    _cI = await self.wifi_manager.handle_configure(i['ssid'], i.get('password') or '')
    self._cg = self.wifi_manager.getIp()
    _cI = {'process': _cI, 'ip': self._cg}
    yield from picoweb.start_response(resp, 'application/json')
    yield from resp.awrite(json.dumps(_cI))
  else:
   client = self.wifi_manager.getSSID()
   _cI = {}
   for i in client:
    if client[i] > -86 and len(i) > 0:
     _cI[i] = client[i]
   _cI['connectSSID'] = self.wifi_manager.getCurrentConnectSSID()
   _cI['no_wifi'] = 0
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cI))
 def _as(self, req, resp):
  self._fA(b'w-set')
  collect()
  if req.method == 'POST':
   _cI = {'process': False}
   i = await self._cS(req)
   if i is not None and 'variable' in i and ('value' in i):
    _cI = {'process': self.setting.handle_configure(i['variable'], i['value'])}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cI))
  else:
   _cI = OrderedDict()
   config = self.setting.getConfig()
   for key in config:
    _cI[key] = config[key]
   for key, value in self.setting._em().items():
    _cI[key] = value
   yield from picoweb.start_response(resp, 'application/json')
   yield from self._br(resp, _cI)
 def _cd(self, req, resp):
  ip = '192.168.4.1'
  try:
   if self.wifi_manager.wlan_sta.isconnected():
    ip = self.wifi_manager.wlan_sta.ifconfig()[0]
  except Exception:
   pass
  _cI = {'ID': ' Wattmeter: {}'.format(self.setting.config['ID']), 'IP': ip}
  yield from picoweb.start_response(resp, 'application/json')
  yield from resp.awrite(json.dumps(_cI))
 def _br(self, resp, obj):
  chunk = ''
  for piece in _aR(obj):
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
  if self._aB is not None:
   try:
    info.update(self._aB())
   except Exception as e:
    info['diag_error'] = str(e)
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._br(resp, info)
 def _cS(self, req, _dG=1024):
  try:
   size = int(req.headers.get(b'Content-Length', req.headers.get(b'content-length', 0)))
  except Exception:
   size = 0
  if size <= 0 or size > _dG:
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
 async def _aI(self):
  try:
   if _bi:
    import ulogging
    self.app.log = ulogging.getLogger('picoweb')
    self.app.debug = 0
    self.app.init()
    await self._serve(self._ea())
   self.app.run(debug=False, host='', port=self.port)
   while True:
    await asyncio.sleep(100)
  except Exception as e:
   reset()
