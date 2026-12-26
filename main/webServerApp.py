import picoweb
from machine import reset, RTC
from time import time, ticks_ms, ticks_diff
import ujson as json
import gc
from gc import collect
from collections import OrderedDict
import uasyncio as asyncio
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
_bi = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for')
_dd = 'web:'
class _aM:
 def __init__(self, wlan, wattmeter, evse, _el, _ea, setting):
  self._el = _el
  self._ea = _ea
  self.wifi_manager = wlan
  self._cf = self.wifi_manager.getIp()
  self.wattmeter = wattmeter
  self.evse = evse
  self.port = 8000
  self._cF = dict()
  self.setting = setting
  self.home = None
  self._eo = [('/', self._fe('main')), ('/datatable', self._fe('datatable')), ('/overview', self._fe('overview')), ('/updateWificlient', self._J), ('/updateSetting', self._as), ('/updateData', self._bF), ('/homeConfig', self._bx), ('/meterDiscovery', self._ab), ('/meterReadings', self._aq), ('/updateEvse', self._bG), ('/evseConfig', self._bt), ('/evseDiscovery', self.evse_discovery), ('/settings', self._fe('settings')), ('/powerChart', self._fe('powerChart')), ('/energyChart', self._fe('energyChart')), ('/getEspID', self._cc), ('/modbusRW', self._cN), ('/diag', self.diag)]
  self._aB = None
  self.app = picoweb.WebApp(None, self._eo)
  self._e()
  self.active = 0
  self.waiting = 0
  self._j()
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
 def _j(self):
  handle = self.app._handle
  async def limited(reader, writer):
   if self.waiting >= 8 or not await self._fn():
    try:
     await writer.aclose()
    except Exception:
     pass
    return
   mark = getattr(self, 'mark', None)
   try:
    if mark:
     mark(b'web')
    collect()
    await handle(reader, writer)
   finally:
    if mark:
     mark(b'web end')
    self.active -= 1
  self.app._handle = limited
 async def _fn(self):
  self.waiting += 1
  try:
   start = ticks_ms()
   while self.active >= 2:
    if ticks_diff(ticks_ms(), start) >= 10000:
     return False
    await asyncio.sleep_ms(20)
   self.active += 1
   return True
  finally:
   self.waiting -= 1
 def _fe(self, name):
  def show(req, resp):
   collect()
   yield from picoweb.start_response(resp)
   yield from self.app.render_template(resp, name + '.html', () if name in ('main', 'overview') else (req,))
  return show
 def _cN(self, req, resp):
  collect()
  if req.method == 'POST':
   _cF = {'process': 0, 'value': 'Bad request'}
   i = await self._cP(req)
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
       async with self._el as w:
        done = await w.readWattmeterRegister(reg, 1)
      else:
       async with self._ea as e:
        done = await e.readEvseRegister(reg, 1, _id)
     elif req_type == 'write':
      if _id == 0:
       async with self._el as w:
        done = await w.writeWattmeterRegister(reg, [data])
      else:
       async with self._ea as e:
        done = await e.writeEvseRegister(reg, [data], _id)
     if done is not None:
      _cF = {'process': 1, 'value': int(done[0] << 8 | done[1])}
     elif req_type in ('read', 'write'):
      _cF = {'process': 0, 'value': 'Error during {} register'.format('reading' if req_type == 'read' else 'writing')}
    except Exception as e:
     _cF = {'process': 0, 'value': str(e)}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cF))
 def _bF(self, req, resp):
  collect()
  _cF = {}
  if req.method == 'POST':
   i = await self._cP(req)
   if i is not None and 'relay' in i:
    if self.wattmeter._I():
     _cF = {'process': 1}
    else:
     _cF = {'process': 0}
   elif i is not None and 'time' in i:
    try:
     t = i['time']
     rtc = RTC()
     rtc.datetime((int(t[2]), int(t[1]), int(t[0]), 0, int(t[3]), int(t[4]), int(t[5]), 0))
     self.wattmeter._aG = time()
     self.wattmeter._cU = True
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
 def _eV(self):
  if self.home is None:
   collect()
   from main import home, meter_lan
   self.home = home.Home(self.wifi_manager, self.setting, meter_lan)
  return self.home
 def _bP(self, resp, data):
  yield from picoweb.start_response(resp, 'application/json', headers='Cache-Control: no-store\r\n')
  yield from self._bq(resp, data)
 def _bx(self, req, resp):
  home = self._eV()
  data = {'error': 'invalid'}
  if req.method == 'GET':
   data = {'config': home.config}
  elif req.method == 'POST' and self._di(req):
   from main.home import _bJ
   body = (yield from self._cP(req, _bJ))
   if body is not None:
    data = (yield from home.save(body))
  yield from self._bP(resp, data)
 def _ab(self, req, resp):
  home = self._eV()
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from home.discover())
  elif req.method == 'POST' and self._di(req):
   body = (yield from self._cP(req, 128))
   if body is not None:
    data = (yield from home.discover(body))
  yield from self._bP(resp, data)
 def _aq(self, req, resp):
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from self._eV()._dE())
  yield from self._bP(resp, data)
 def _bG(self, req, resp):
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._bq(resp, self.evse.snapshot())
 def _bt(self, req, resp):
  collect()
  stations = self.evse.stations()
  data = {'process': False, 'error': 'invalid'}
  if req.method == 'GET':
   data = stations.config()
  elif req.method == 'POST' and self._di(req):
   body = await self._cP(req, 3072)
   if body is not None:
    data = await stations.save(body)
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._bq(resp, data)
 def evse_discovery(self, req, resp):
  collect()
  stations = self.evse.stations()
  data = {'stations': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = await stations.search()
  elif req.method == 'POST' and self._di(req):
   body = await self._cP(req)
   if body is not None:
    data = await stations.search(body)
  yield from self._bP(resp, data)
 def _di(self, req):
  for key in req.headers:
   if key.lower() == b'content-type':
    return req.headers[key].lower().split(b';', 1)[0].strip() == b'application/json'
  return False
 def _J(self, req, resp):
  collect()
  if req.method == 'POST':
   _cF = {}
   i = await self._cP(req)
   if i is None or not i.get('ssid'):
    yield from picoweb.jsonify(resp, {'process': 0, 'ip': self._cf})
    return
   if i['ssid'] == 'no_wifi':
    with open('wifi.dat', 'w') as f:
     f.write('')
    reset()
   else:
    _cF = await self.wifi_manager.handle_configure(i['ssid'], i.get('password') or '')
    self._cf = self.wifi_manager.getIp()
    _cF = {'process': _cF, 'ip': self._cf}
    yield from picoweb.start_response(resp, 'application/json')
    yield from resp.awrite(json.dumps(_cF))
  else:
   client = self.wifi_manager.getSSID()
   _cF = {}
   for i in client:
    if client[i] > -86 and len(i) > 0:
     _cF[i] = client[i]
   _cF['connectSSID'] = self.wifi_manager.getCurrentConnectSSID()
   _cF['no_wifi'] = 0
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cF))
 def _as(self, req, resp):
  collect()
  if req.method == 'POST':
   _cF = {'process': False}
   i = await self._cP(req)
   if i is not None and 'variable' in i and ('value' in i):
    _cF = {'process': self.setting.handle_configure(i['variable'], i['value'])}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cF))
  else:
   _cF = OrderedDict()
   config = self.setting.getConfig()
   for key in config:
    _cF[key] = config[key]
   for key, value in self.setting._eb().items():
    _cF[key] = value
   yield from picoweb.start_response(resp, 'application/json')
   yield from self._bq(resp, _cF)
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
 def _bq(self, resp, obj):
  chunk = ''
  for piece in _aR(obj):
   chunk += piece
   if len(chunk) >= 256:
    yield from resp.awrite(chunk)
    chunk = ''
  if chunk:
   yield from resp.awrite(chunk)
 def diag(self, req, resp):
  collect()
  free = gc.mem_free()
  info = {'version': self.setting.config.get('txt,ACTUAL SW VERSION'), 'mem_free': free, 'mem_alloc': gc.mem_alloc()}
  try:
   import esp32
   heap = esp32.idf_heap_info(esp32.HEAP_DATA)
   info['idf_free'] = sum((h[1] for h in heap))
   info['idf_largest'] = max((h[2] for h in heap))
   info['idf_min'] = sum((h[3] for h in heap))
  except Exception:
   pass
  info['largest_block'] = self.largest_block(free)
  if self._aB is not None:
   try:
    info.update(self._aB())
   except Exception as e:
    info['diag_error'] = str(e)
  yield from picoweb.start_response(resp, 'application/json')
  yield from resp.awrite(json.dumps(info))
 def largest_block(self, free):
  lo = 0
  hi = min(free, 2048)
  while hi - lo > 64:
   mid = (lo + hi) // 2
   try:
    block = bytearray(mid)
    del block
    lo = mid
   except MemoryError:
    hi = mid
   collect()
  return lo
 def _cP(self, req, _dA=1024):
  try:
   size = int(req.headers.get(b'Content-Length', req.headers.get(b'content-length', 0)))
  except Exception:
   size = 0
  if size <= 0 or size > _dA:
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
   self.app.run(debug=False, host='', port=self.port)
   while True:
    await asyncio.sleep(100)
  except Exception as e:
   reset()
