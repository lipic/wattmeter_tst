import sys
for _fq in ('bootloader', 'mip', 'requests', 'urequests'):
 sys.modules.pop(_fq, None)
from gc import mem_free, mem_alloc, collect
collect()
_eb = [mem_alloc()]
import uasyncio as asyncio
import network
import time
import ledHandler
import wattmeterComInterface
try:
 from main import evseComInterface
except Exception as e:
 import evseComInterface
import ntptime
from asyn import Lock
try:
 from gc import threshold
except ImportError:
 threshold = None
from machine import Pin, WDT, RTC, reset
from struct import calcsize, pack_into, unpack
try:
 from esp32 import idf_heap_info, HEAP_DATA
except ImportError:
 idf_heap_info = None
from main import webServerApp
from main import wattmeter
from main import evse
from main import __config__
from main.ondemand import _eR
collect()
_eb.append(mem_alloc())
_be = (3, 4)
_bh = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for') and hasattr(asyncio, 'open_connection')
def _reset_cause():
 try:
  import machine
  cause = machine.reset_cause()
 except Exception:
  return '?'
 for name in ('PWRON_RESET', 'HARD_RESET', 'WDT_RESET', 'DEEPSLEEP_RESET', 'SOFT_RESET'):
  if getattr(machine, name, None) == cause:
   return '{} ({})'.format(cause, name)
 return str(cause)
_dP = 'AP:'
_db = 'sys:'
_da = 'err:'
_dc = 'web:'
_rtc = RTC()
_BOX = '<8sIIII8sII'
_box = bytearray(calcsize(_BOX))
_low = [4294967295, 0, b'', 0, 0]
_web = [None]
def _aR(largest):
 size = mem_free() + mem_alloc()
 return size - largest if sys.implementation.version >= (1, 21) else size
def _fo(step):
 try:
  free = low = largest = 0
  now = time.ticks_ms() // 1000
  for heap in idf_heap_info(HEAP_DATA) if idf_heap_info else ():
   free += heap[1]
   low += heap[3]
   largest = max(largest, heap[2])
  if low < _low[0]:
   _low[0] = low
   _low[1] = now
   _low[2] = bytes(_box[:8])
   _low[3] = _aR(largest)
   _low[4] = _web[0].active if _web[0] else 0
  pack_into(_BOX, _box, 0, step, now, free, low, _low[1], _low[2], _low[3], _low[4])
  _rtc.memory(_box)
 except Exception:
  pass
class _fd:
 def __init__(self, again):
  self.wait = 3600 if again else 300
  self.heap = None
  self.count = 0
 def check(self, uptime_s):
  if idf_heap_info is None:
   return False
  free = largest = 0
  for heap in idf_heap_info(HEAP_DATA):
   free += heap[1]
   largest = max(largest, heap[2])
  size = _aR(largest)
  if self.heap is None or size < self.heap:
   self.heap = size
  if free < 6000 and size > self.heap + 2048:
   self.count += 1
  else:
   self.count = 0
  return self.count >= 20 and uptime_s >= self.wait
def _fC(step):
 return str(step.split(b'\x00')[0], 'ascii')
def _last_run():
 try:
  raw = bytes(_rtc.memory())
  if len(raw) != len(_box):
   return (_fC(raw[:8]), None)
  step, up, free, low, _eU, _dB, heap, web = unpack(_BOX, raw)
  return (_fC(step), {'uptime_s': up, 'idf_free': free, 'idf_min': low, 'idf_min_at_s': _eU, 'idf_min_step': _fC(_dB), 'idf_min_python': heap, 'idf_min_web': web})
 except Exception:
  return ('?', None)
def _preload(stations):
 _fo(b'preload')
 for name in ('meter_lan', 'home') + (('evse_wifi',) if stations else ()):
  collect()
  try:
   __import__('main.' + name)
  except Exception as e:
   pass
 collect()
class TaskHandler:
 def __init__(self, wifi):
  self.setting = __config__.Config()
  self.setting.getConfig()
  self.wifiManager = wifi
  self._P = False
  if self.setting.config['DHCP'] == '0':
   if self.wifiManager.isConnected():
    self._aD()
  _aF = wattmeterComInterface.Interface(9600, lock=Lock(200))
  evseInterface = evseComInterface.Interface(9600, lock=Lock(200))
  self.wattmeter = wattmeter.Wattmeter(_aF, self.setting)
  self.evse = evse.Evse(self.wattmeter, evseInterface, self.setting, wifi)
  self.webServerApp = webServerApp._aK(wifi, self.wattmeter, self.evse, _aF, evseInterface, self.setting)
  self.reset_cause = _reset_cause()
  self.last_step, self.last_run = _last_run()
  self.fuse = _fd(self.last_step == 'fuse')
  _web[0] = self.webServerApp
  self.webServerApp.mark = _fo
  self.evse.mark = _fo
  _preload(self.setting.links)
  self._cV = 0
  self._aS = time.ticks_ms()
  self.webServerApp._az = self._cH
  self.modbus_tcp = None
  if self.setting._cd('sw,MODBUS-TCP', False):
   try:
    from main.modbus_tcp import _R
    self.modbus_tcp = _R(wattmeter_data=self.wattmeter._bU.data, setting_data=self.setting.config, wifi=wifi, port=502)
   except Exception as e:
    import modbusTcp
    self.modbus_tcp = modbusTcp.Server(_aF, evseInterface)
  collect()
  _eb.append(mem_alloc())
  self._d = False
  self.wdt = WDT(timeout=60000)
  self._X = ledHandler.ledHandler(21, 1, 2, 40)
  self._an = ledHandler.ledHandler(22, 1, 2, 20)
  self._eS = Pin(23, Pin.OUT)
  self.errors = 0
  self._Q = 0
  self.wlan_ap = network.WLAN(network.AP_IF)
  try:
   network.WLAN(network.STA_IF).config(pm=network.WLAN.PM_NONE)
  except Exception as e:
   pass
  self._ee = 1200
  self._bn = 0
  self._bo = None
  self._dJ()
 def _aD(self):
  try:
   ssid = self.wifiManager.wlan_sta.config('essid')
   pwd = ''
   profiles = self.wifiManager.read_profiles()
   if ssid in profiles:
    pwd = profiles[ssid]
   self.wifiManager.disconnect()
   self.wifiManager.wlan_sta.ifconfig((self.setting.config['STATIC_IP'], self.setting.config['MASK'], self.setting.config['GATEWAY'], self.setting.config['DNS']))
   self.wifiManager.wlan_sta.connect(ssid, pwd)
   self._P = True
   _al = self.wifiManager.wlan_sta.ifconfig()
  except Exception as e:
   pass
 async def _el(self):
  while True:
   await self._an.ledHandler()
   await asyncio.sleep(0.1)
 async def _dA(self):
  while True:
   await self._X.ledHandler()
   await asyncio.sleep(0.1)
 async def _bC(self):
  while True:
   if self.wifiManager.isConnected() and self.wattmeter._cT == False:
    try:
     _fo(b'ntp')
     ntptime.host = '129.6.15.28'
     ntptime.settime()
     rtc = RTC()
     import utime
     _er = utime.time()
     _af = int(self.setting.config['in,TIME-ZONE'])
     _es = _er + _af * 3600
     _cj = utime.localtime(_es)
     if len(_cj) == 8:
      year, _fG, mday, hour, _eV, second, _ev, _ew = _cj
      rtc.datetime((year, _fG, mday, 0, hour, _eV, second, 0))
      self.wattmeter._cT = True
      self._X.removeState(16)
      self.errors &= ~16
     else:
      pass
    except Exception as e:
     self._X.addState(16)
     self.errors |= 16
   await asyncio.sleep(10)
   collect()
 def _v(self):
  ifconfig = self.wifiManager.wlan_sta.ifconfig()
  for index, name in ((0, 'STATIC_IP'), (1, 'MASK'), (2, 'GATEWAY'), (3, 'DNS')):
   if self.setting.config.get(name) != ifconfig[index]:
    self.setting.handle_configure(name, ifconfig[index])
 def _cg(self):
  try:
   return bool(self.wlan_ap.active())
  except Exception as e:
   return None
 def _dJ(self):
  try:
   self.wlan_ap.active(True)
  except Exception as e:
   return
  try:
   self.wlan_ap.config(essid=self.wifiManager.ap_ssid, password=self.wifiManager.ap_password, authmode=self.wifiManager.ap_authmode)
  except Exception as e:
   self._cU()
 def _cU(self):
  try:
   self.wlan_ap.active(False)
  except Exception as e:
   pass
 def _cn(self, enabled):
  if enabled:
   self._an.addState(1)
  else:
   self._an.removeState(1)
  current = self._cg()
  if current == enabled:
   self._bo = enabled
   self._bn = 0
   return
  if current is None and self._bo == enabled:
   return
  if enabled:
   self._dJ()
  else:
   self._cU()
  current = self._cg()
  if current is None:
   self._bo = enabled
   self._bn = 0
  elif current == enabled:
   self._bo = enabled
   self._bn = 0
  else:
   self._bn += 1
   if self._bn == 1 or self._bn % 60 == 0:
    pass
 async def _cA(self):
  while True:
   try:
    if self._ee > 0:
     self._ee -= 1
    _bS = self.setting._cd('sw,Wi-Fi AP', True)
    self._cn(_bS or self._ee > 0)
   except Exception as e:
    pass
   await asyncio.sleep(1)
 def _co(self):
  if self.wifiManager.isConnected():
   try:
    return self.wifiManager.wlan_sta.ifconfig()[0]
   except Exception as e:
    return None
  if self._cg():
   return '192.168.4.1'
  return None
 def _ch(self):
  try:
   for state in self.evse._bU.data['EV_STATE']:
    if state in _be:
     return True
  except Exception as e:
   pass
  return False
 async def _O(self):
  start = time.ticks_ms()
  await asyncio.sleep_ms(200)
  return time.ticks_diff(time.ticks_ms(), start) - 200 < 2000
 async def _dM(self):
  ip = self._co()
  if ip is None:
   return None
  writer = None
  try:
   reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, self.webServerApp.port), 20)
   writer.write(b'GET /getEspID HTTP/1.0\r\n\r\n')
   await asyncio.wait_for(writer.drain(), 20)
   response = await asyncio.wait_for(reader.read(15), 20)
   ok = response is not None and response.startswith(b'HTTP/')
   _eh = 0
   while _eh < 1024:
    rest = await asyncio.wait_for(reader.read(128), 20)
    if not rest:
     break
    _eh += len(rest)
   return ok
  except Exception as e:
   return False
  finally:
   if writer is not None:
    try:
     writer.close()
     await writer.wait_closed()
    except Exception:
     pass
 async def _bH(self):
  if not _bh:
   return
  fails = 0
  _eX = False
  await asyncio.sleep(300)
  while True:
   _fo(b'probe')
   try:
    ok = await self._dM()
    if ok is None:
     pass
    elif ok:
     fails = 0
     _eX = True
    elif not await self._O():
     fails = fails - 1 if fails > 0 else 0
    else:
     fails += 1
     if fails >= 8:
      fails = 8
      if not _eX:
       pass
      elif self._ch():
       pass
      else:
       await asyncio.sleep(1)
       reset()
   except Exception as e:
    pass
   await asyncio.sleep(60)
 async def _bI(self):
  while True:
   _fo(b'wifi')
   try:
    if self.wifiManager.isConnected():
     if self.setting.config['DHCP'] == '0' and (not self._P):
      self._aD()
     elif self.setting.config['DHCP'] == '1':
      self._v()
     self._an.addState(2)
     if not self._d:
      self._d = True
    else:
     self._P = False
     self._an.removeState(2)
     if len(self.wifiManager.read_profiles()) != 0:
      if self._Q > 30:
       self._Q = 0
       result = await self.wifiManager.get_connection()
       if result:
        self._d = False
      self._Q = self._Q + 1
    self._X.removeState(8)
    self.errors &= ~8
   except Exception as e:
    self._X.addState(8)
    self.errors |= 8
   collect()
   await asyncio.sleep(2)
 async def _F(self):
  while True:
   _fo(b'watt')
   try:
    await self.wattmeter._H()
    self._X.removeState(2)
    self.errors &= ~2
   except Exception as e:
    self._X.addState(2)
    self.errors |= 2
   _fo(b'evse')
   try:
    await self.evse.evse_handler()
    self._X.removeState(1)
    self.errors &= ~1
   except Exception as e:
    self._X.addState(1)
    self.errors |= 1
   _fo(b'gc')
   collect()
   await asyncio.sleep_ms(max(0, 1500 - self.evse._bA))
 async def _ap(self):
  tick = 0
  _dy = None
  while True:
   self.wdt.feed()
   try:
    now = time.ticks_ms()
    self._cV += time.ticks_diff(now, self._aS)
    self._aS = now
    self.setting.config['ERRORS'] = str(self.errors)
    collect()
    if self.fuse.check(self._cV // 1000):
     _fo(b'fuse')
     reset()
    tick += 1
    if tick >= 60:
     tick = 0
     if len(_eb) < 4:
      _eb.append(mem_alloc())
   except Exception as e:
    msg = str(e)
    if msg != _dy:
     _dy = msg
   await asyncio.sleep(1)
 def _cH(self):
  return {'uptime_s': self._cV // 1000, 'reset_cause': self.reset_cause, 'last_step': self.last_step, 'last_run': self.last_run, 'mem_stages': _eb, 'idf_min_at_s': _low[1], 'idf_min_step': _fC(_low[2]), 'idf_min_python': _low[3], 'idf_min_web': _low[4], 'errors': self.errors, 'wattmeter_ok': self.wattmeter._bV(), 'evse_rs485': getattr(self.evse._am, 'stats', None)}
 async def _Z(self):
  while True:
   try:
    if self.wifiManager.isConnected():
     collect()
     _fo(b'lan')
     from main import meter_lan
     await meter_lan.respond(self.wifiManager, self.setting, self.wattmeter)
   except Exception as e:
    pass
   await asyncio.sleep(5)
 def mainTaskHandlerRun(self):
  if threshold is not None:
   threshold(8192)
  loop = asyncio.get_event_loop()
  _eR((TaskHandler, '__init__'), (__config__.Config, '__init__'), (evse.Evse, '__init__'), (evse._cp, '__init__'), (wattmeter.Wattmeter, '__init__'), (wattmeter._cp, '__init__'), (webServerApp._aK, '__init__'), (webServerApp._aK, '_install_request_timeout'), (evseComInterface.Interface, '__init__'))
  for name in ('_preload', '_last_run', '_reset_cause'):
   globals().pop(name, None)
  loop.create_task(self._bI())
  loop.create_task(self._cA())
  loop.create_task(self._ap())
  loop.create_task(self._bC())
  loop.create_task(self._F())
  loop.create_task(self._dA())
  loop.create_task(self._el())
  loop.create_task(self.webServerApp._aG())
  loop.create_task(self._bH())
  loop.create_task(self._Z())
  if self.modbus_tcp is not None:
   loop.create_task(self.modbus_tcp.run())
  loop.run_forever()
