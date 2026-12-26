import picoweb
from machine import reset, RTC
from time import time, ticks_ms, ticks_diff
import ujson as json
import gc
from gc import collect
from collections import OrderedDict
import uasyncio as asyncio
collect()
def _aO(obj):
 if isinstance(obj, dict):
  yield '{'
  first = True
  for key in list(obj.keys()):
   if not first:
    yield ','
   first = False
   yield json.dumps(key)
   yield ':'
   for piece in _aO(obj.get(key)):
    yield piece
  yield '}'
 elif isinstance(obj, (list, tuple)):
  yield '['
  for i in range(len(obj)):
   if i:
    yield ','
   for piece in _aO(obj[i]):
    yield piece
  yield ']'
 else:
  yield json.dumps(obj)
_bf = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for')
_cY = 'web:'
class _aJ:
 def __init__(self, wlan, wattmeter, evse, _eb, _dR, setting):
  self._eb = _eb
  self._dR = _dR
  self.wifi_manager = wlan
  self._cb = self.wifi_manager.getIp()
  self.wattmeter = wattmeter
  self.evse = evse
  self.port = 8000
  self._cA = dict()
  self.setting = setting
  self.home = None
  self._ee = [('/', self._eT('main')), ('/datatable', self._eT('datatable')), ('/overview', self._eT('overview')), ('/updateWificlient', self._H), ('/updateSetting', self._ap), ('/updateData', self._bC), ('/homeConfig', self._bt), ('/meterDiscovery', self._Y), ('/meterReadings', self._an), ('/updateEvse', self._bD), ('/evseConfig', self._bq), ('/evseDiscovery', self.evse_discovery), ('/settings', self._eT('settings')), ('/powerChart', self._eT('powerChart')), ('/energyChart', self._eT('energyChart')), ('/getEspID', self._bY), ('/modbusRW', self._cI), ('/diag', self.diag)]
  self._ay = None
  self.app = picoweb.WebApp(None, self._ee)
  self._e()
  self.active = 0
  self.waiting = 0
  self._j()
 def _e(self):
  if hasattr(self.app, '_handle_conn'):
   return
  if not _bf:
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
   if self.waiting >= 8 or not await self._fc():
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
 async def _fc(self):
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
 def _eT(self, name):
  def show(req, resp):
   collect()
   yield from picoweb.start_response(resp)
   yield from self.app.render_template(resp, name + '.html', () if name in ('main', 'overview') else (req,))
  return show
 def _cI(self, req, resp):
  collect()
  if req.method == 'POST':
   _cA = {'process': 0, 'value': 'Bad request'}
   i = await self._cK(req)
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
       async with self._eb as w:
        done = await w.readWattmeterRegister(reg, 1)
      else:
       async with self._dR as e:
        done = await e.readEvseRegister(reg, 1, _id)
     elif req_type == 'write':
      if _id == 0:
       async with self._eb as w:
        done = await w.writeWattmeterRegister(reg, [data])
      else:
       async with self._dR as e:
        done = await e.writeEvseRegister(reg, [data], _id)
     if done is not None:
      _cA = {'process': 1, 'value': int(done[0] << 8 | done[1])}
     elif req_type in ('read', 'write'):
      _cA = {'process': 0, 'value': 'Error during {} register'.format('reading' if req_type == 'read' else 'writing')}
    except Exception as e:
     _cA = {'process': 0, 'value': str(e)}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cA))
 def _bC(self, req, resp):
  collect()
  _cA = {}
  if req.method == 'POST':
   i = await self._cK(req)
   if i is not None and 'relay' in i:
    if self.wattmeter._G():
     _cA = {'process': 1}
    else:
     _cA = {'process': 0}
   elif i is not None and 'time' in i:
    try:
     t = i['time']
     rtc = RTC()
     rtc.datetime((int(t[2]), int(t[1]), int(t[0]), 0, int(t[3]), int(t[4]), int(t[5]), 0))
     self.wattmeter._aD = time()
     self.wattmeter._cP = True
     _cA = {'process': 'OK'}
    except Exception:
     _cA = {'process': 0}
   yield from picoweb.jsonify(resp, _cA)
  else:
   if getattr(req, 'qs', '') == 'meter=1':
    values = self.wattmeter._bQ.data
    yield from picoweb.jsonify(resp, {k: values.get(k) for k in ('ID', 'P1', 'P2', 'P3')})
    return
   _bo = int(self.setting.config['chargeMode'])
   self.wattmeter._bQ.data['chargeMode'] = _bo
   yield from picoweb.start_response(resp, 'application/json')
   yield from self._bn(resp, self.wattmeter._bQ.data)
 def _eK(self):
  if self.home is None:
   collect()
   from main import home, meter_lan
   self.home = home.Home(self.wifi_manager, self.setting, meter_lan)
  return self.home
 def _bL(self, resp, data):
  yield from picoweb.start_response(resp, 'application/json', headers='Cache-Control: no-store\r\n')
  yield from self._bn(resp, data)
 def _bt(self, req, resp):
  home = self._eK()
  data = {'error': 'invalid'}
  if req.method == 'GET':
   data = {'config': home.config}
  elif req.method == 'POST' and self._dc(req):
   from main.home import _bG
   body = (yield from self._cK(req, _bG))
   if body is not None:
    data = (yield from home.save(body))
  yield from self._bL(resp, data)
 def _Y(self, req, resp):
  home = self._eK()
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from home.discover())
  elif req.method == 'POST' and self._dc(req):
   body = (yield from self._cK(req, 128))
   if body is not None:
    data = (yield from home.discover(body))
  yield from self._bL(resp, data)
 def _an(self, req, resp):
  data = {'meters': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = (yield from self._eK()._dx())
  yield from self._bL(resp, data)
 def _bD(self, req, resp):
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._bn(resp, self.evse.snapshot())
 def _bq(self, req, resp):
  collect()
  stations = self.evse.stations()
  data = {'process': False, 'error': 'invalid'}
  if req.method == 'GET':
   data = stations.config()
  elif req.method == 'POST' and self._dc(req):
   body = await self._cK(req, 3072)
   if body is not None:
    data = await stations.save(body)
  yield from picoweb.start_response(resp, 'application/json')
  yield from self._bn(resp, data)
 def evse_discovery(self, req, resp):
  collect()
  stations = self.evse.stations()
  data = {'stations': [], 'error': 'invalid'}
  if req.method == 'GET':
   data = await stations.search()
  elif req.method == 'POST' and self._dc(req):
   body = await self._cK(req)
   if body is not None:
    data = await stations.search(body)
  yield from self._bL(resp, data)
 def _dc(self, req):
  for key in req.headers:
   if key.lower() == b'content-type':
    return req.headers[key].lower().split(b';', 1)[0].strip() == b'application/json'
  return False
 def _H(self, req, resp):
  collect()
  if req.method == 'POST':
   _cA = {}
   i = await self._cK(req)
   if i is None or not i.get('ssid'):
    yield from picoweb.jsonify(resp, {'process': 0, 'ip': self._cb})
    return
   if i['ssid'] == 'no_wifi':
    with open('wifi.dat', 'w') as f:
     f.write('')
    reset()
   else:
    _cA = await self.wifi_manager.handle_configure(i['ssid'], i.get('password') or '')
    self._cb = self.wifi_manager.getIp()
    _cA = {'process': _cA, 'ip': self._cb}
    yield from picoweb.start_response(resp, 'application/json')
    yield from resp.awrite(json.dumps(_cA))
  else:
   client = self.wifi_manager.getSSID()
   _cA = {}
   for i in client:
    if client[i] > -86 and len(i) > 0:
     _cA[i] = client[i]
   _cA['connectSSID'] = self.wifi_manager.getCurrentConnectSSID()
   _cA['no_wifi'] = 0
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cA))
 def _ap(self, req, resp):
  collect()
  if req.method == 'POST':
   _cA = {'process': False}
   i = await self._cK(req)
   if i is not None and 'variable' in i and ('value' in i):
    _cA = {'process': self.setting.handle_configure(i['variable'], i['value'])}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cA))
  else:
   _cA = OrderedDict()
   config = self.setting.getConfig()
   for key in config:
    _cA[key] = config[key]
   for key, value in self.setting._dS().items():
    _cA[key] = value
   yield from picoweb.start_response(resp, 'application/json')
   yield from self._bn(resp, _cA)
 def _bY(self, req, resp):
  ip = '192.168.4.1'
  try:
   if self.wifi_manager.wlan_sta.isconnected():
    ip = self.wifi_manager.wlan_sta.ifconfig()[0]
  except Exception:
   pass
  _cA = {'ID': ' Wattmeter: {}'.format(self.setting.config['ID']), 'IP': ip}
  yield from picoweb.start_response(resp, 'application/json')
  yield from resp.awrite(json.dumps(_cA))
 def _bn(self, resp, obj):
  chunk = ''
  for piece in _aO(obj):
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
  if self._ay is not None:
   try:
    info.update(self._ay())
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
 def _cK(self, req, _dt=1024):
  try:
   size = int(req.headers.get(b'Content-Length', req.headers.get(b'content-length', 0)))
  except Exception:
   size = 0
  if size <= 0 or size > _dt:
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
 async def _aF(self):
  try:
   self.app.run(debug=False, host='', port=self.port)
   while True:
    await asyncio.sleep(100)
  except Exception as e:
   reset()
