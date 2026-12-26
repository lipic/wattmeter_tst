import sys
for _fq in ('bootloader', 'mip', 'requests', 'urequests'):
 sys.modules.pop(_fq, None)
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
from gc import mem_free, mem_alloc, collect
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
collect()
_bf = (3, 4)
_bi = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for') and hasattr(asyncio, 'open_connection')
def _aS():
 try:
  import machine
  cause = machine.reset_cause()
 except Exception:
  return '?'
 for name in ('PWRON_RESET', 'HARD_RESET', 'WDT_RESET', 'DEEPSLEEP_RESET', 'SOFT_RESET'):
  if getattr(machine, name, None) == cause:
   return '{} ({})'.format(cause, name)
 return str(cause)
_dS = 'AP:'
_df = 'sys:'
_de = 'err:'
_dg = 'web:'
_rtc = RTC()
_BOX = '<8sIIII8sII'
_box = bytearray(calcsize(_BOX))
_low = [4294967295, 0, b'', 0, 0]
_web = [None]
def _fo(step):
 try:
  free = low = 0
  now = time.ticks_ms() // 1000
  for heap in idf_heap_info(HEAP_DATA) if idf_heap_info else ():
   free += heap[1]
   low += heap[3]
  if low < _low[0]:
   _low[0] = low
   _low[1] = now
   _low[2] = bytes(_box[:8])
   _low[3] = mem_free() + mem_alloc()
   _low[4] = _web[0].active if _web[0] else 0
  pack_into(_BOX, _box, 0, step, now, free, low, _low[1], _low[2], _low[3], _low[4])
  _rtc.memory(_box)
 except Exception:
  pass
def _fC(step):
 return str(step.split(b'\x00')[0], 'ascii')
def _cw():
 try:
  raw = bytes(_rtc.memory())
  if len(raw) != len(_box):
   return (_fC(raw[:8]), None)
  step, up, free, low, _eV, _dF, heap, web = unpack(_BOX, raw)
  return (_fC(step), {'uptime_s': up, 'idf_free': free, 'idf_min': low, 'idf_min_at_s': _eV, 'idf_min_step': _fC(_dF), 'idf_min_python': heap, 'idf_min_web': web})
 except Exception:
  return ('?', None)
def _dq(stations):
 _fo(b'preload')
 for name in ('meter_lan', 'home') + (('evse_wifi', 'evse_discovery') if stations else ()):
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
  self._R = False
  if self.setting.config['DHCP'] == '0':
   if self.wifiManager.isConnected():
    self._aF()
  _aH = wattmeterComInterface.Interface(9600, lock=Lock(200))
  evseInterface = evseComInterface.Interface(9600, lock=Lock(200))
  self.wattmeter = wattmeter.Wattmeter(_aH, self.setting)
  self.evse = evse.Evse(self.wattmeter, evseInterface, self.setting, wifi)
  self.webServerApp = webServerApp._aM(wifi, self.wattmeter, self.evse, _aH, evseInterface, self.setting)
  self.reset_cause = _aS()
  self.last_step, self.last_run = _cw()
  _web[0] = self.webServerApp
  self.webServerApp.mark = _fo
  self.evse.mark = _fo
  _dq(self.setting.links)
  self._cZ = 0
  self._aT = time.ticks_ms()
  self.webServerApp._aB = self._cK
  self.modbus_tcp = None
  if self.setting._ce('sw,MODBUS-TCP', False):
   try:
    from main.modbus_tcp import _T
    self.modbus_tcp = _T(wattmeter_data=self.wattmeter._bV.data, setting_data=self.setting.config, wifi=wifi, port=502)
   except Exception as e:
    import modbusTcp
    self.modbus_tcp = modbusTcp.Server(_aH, evseInterface)
  collect()
  self._d = False
  self.wdt = WDT(timeout=60000)
  self._Z = ledHandler.ledHandler(21, 1, 2, 40)
  self._ap = ledHandler.ledHandler(22, 1, 2, 20)
  self._eT = Pin(23, Pin.OUT)
  self.errors = 0
  self._S = 0
  self.wlan_ap = network.WLAN(network.AP_IF)
  try:
   network.WLAN(network.STA_IF).config(pm=network.WLAN.PM_NONE)
  except Exception as e:
   pass
  self._eg = 1200
  self._bo = 0
  self._bp = None
  self._dN()
 def _aF(self):
  try:
   ssid = self.wifiManager.wlan_sta.config('essid')
   pwd = ''
   profiles = self.wifiManager.read_profiles()
   if ssid in profiles:
    pwd = profiles[ssid]
   self.wifiManager.disconnect()
   self.wifiManager.wlan_sta.ifconfig((self.setting.config['STATIC_IP'], self.setting.config['MASK'], self.setting.config['GATEWAY'], self.setting.config['DNS']))
   self.wifiManager.wlan_sta.connect(ssid, pwd)
   self._R = True
   _an = self.wifiManager.wlan_sta.ifconfig()
  except Exception as e:
   pass
 async def _en(self):
  while True:
   await self._ap.ledHandler()
   await asyncio.sleep(0.1)
 async def _dE(self):
  while True:
   await self._Z.ledHandler()
   await asyncio.sleep(0.1)
 async def _bD(self):
  while True:
   if self.wifiManager.isConnected() and self.wattmeter._cX == False:
    try:
     _fo(b'ntp')
     ntptime.host = '129.6.15.28'
     ntptime.settime()
     rtc = RTC()
     import utime
     _et = utime.time()
     _ah = int(self.setting.config['in,TIME-ZONE'])
     _eu = _et + _ah * 3600
     _ck = utime.localtime(_eu)
     if len(_ck) == 8:
      year, _fG, mday, hour, _eW, second, _ex, _ey = _ck
      rtc.datetime((year, _fG, mday, 0, hour, _eW, second, 0))
      self.wattmeter._cX = True
      self._Z.removeState(16)
      self.errors &= ~16
     else:
      pass
    except Exception as e:
     self._Z.addState(16)
     self.errors |= 16
   await asyncio.sleep(10)
   collect()
 def _x(self):
  ifconfig = self.wifiManager.wlan_sta.ifconfig()
  for index, name in ((0, 'STATIC_IP'), (1, 'MASK'), (2, 'GATEWAY'), (3, 'DNS')):
   if self.setting.config.get(name) != ifconfig[index]:
    self.setting.handle_configure(name, ifconfig[index])
 def _ch(self):
  try:
   return bool(self.wlan_ap.active())
  except Exception as e:
   return None
 def _dN(self):
  try:
   self.wlan_ap.active(True)
  except Exception as e:
   return
  try:
   self.wlan_ap.config(essid=self.wifiManager.ap_ssid, password=self.wifiManager.ap_password, authmode=self.wifiManager.ap_authmode)
  except Exception as e:
   self._cY()
 def _cY(self):
  try:
   self.wlan_ap.active(False)
  except Exception as e:
   pass
 def _co(self, enabled):
  if enabled:
   self._ap.addState(1)
  else:
   self._ap.removeState(1)
  current = self._ch()
  if current == enabled:
   self._bp = enabled
   self._bo = 0
   return
  if current is None and self._bp == enabled:
   return
  if enabled:
   self._dN()
  else:
   self._cY()
  current = self._ch()
  if current is None:
   self._bp = enabled
   self._bo = 0
  elif current == enabled:
   self._bp = enabled
   self._bo = 0
  else:
   self._bo += 1
   if self._bo == 1 or self._bo % 60 == 0:
    pass
 async def _cD(self):
  while True:
   try:
    if self._eg > 0:
     self._eg -= 1
    _bT = self.setting._ce('sw,Wi-Fi AP', True)
    self._co(_bT or self._eg > 0)
   except Exception as e:
    pass
   await asyncio.sleep(1)
 def _cp(self):
  if self.wifiManager.isConnected():
   try:
    return self.wifiManager.wlan_sta.ifconfig()[0]
   except Exception as e:
    return None
  if self._ch():
   return '192.168.4.1'
  return None
 def _ci(self):
  try:
   for state in self.evse._bV.data['EV_STATE']:
    if state in _bf:
     return True
  except Exception as e:
   pass
  return False
 async def _Q(self):
  start = time.ticks_ms()
  await asyncio.sleep_ms(200)
  return time.ticks_diff(time.ticks_ms(), start) - 200 < 2000
 async def _dP(self):
  ip = self._cp()
  if ip is None:
   return None
  writer = None
  try:
   reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, self.webServerApp.port), 20)
   writer.write(b'GET /getEspID HTTP/1.0\r\n\r\n')
   await asyncio.wait_for(writer.drain(), 20)
   response = await asyncio.wait_for(reader.read(15), 20)
   ok = response is not None and response.startswith(b'HTTP/')
   _ej = 0
   while _ej < 1024:
    rest = await asyncio.wait_for(reader.read(128), 20)
    if not rest:
     break
    _ej += len(rest)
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
 async def _bI(self):
  if not _bi:
   return
  fails = 0
  _eY = False
  await asyncio.sleep(300)
  while True:
   _fo(b'probe')
   try:
    ok = await self._dP()
    if ok is None:
     pass
    elif ok:
     fails = 0
     _eY = True
    elif not await self._Q():
     fails = fails - 1 if fails > 0 else 0
    else:
     fails += 1
     if fails >= 8:
      fails = 8
      if not _eY:
       pass
      elif self._ci():
       pass
      else:
       await asyncio.sleep(1)
       reset()
   except Exception as e:
    pass
   await asyncio.sleep(60)
 async def _bJ(self):
  while True:
   _fo(b'wifi')
   try:
    if self.wifiManager.isConnected():
     if self.setting.config['DHCP'] == '0' and (not self._R):
      self._aF()
     elif self.setting.config['DHCP'] == '1':
      self._x()
     self._ap.addState(2)
     if not self._d:
      self._d = True
    else:
     self._R = False
     self._ap.removeState(2)
     if len(self.wifiManager.read_profiles()) != 0:
      if self._S > 30:
       self._S = 0
       result = await self.wifiManager.get_connection()
       if result:
        self._d = False
      self._S = self._S + 1
    self._Z.removeState(8)
    self.errors &= ~8
   except Exception as e:
    self._Z.addState(8)
    self.errors |= 8
   collect()
   await asyncio.sleep(2)
 async def _G(self):
  while True:
   _fo(b'watt')
   try:
    await self.wattmeter._J()
    self._Z.removeState(2)
    self.errors &= ~2
   except Exception as e:
    self._Z.addState(2)
    self.errors |= 2
   _fo(b'evse')
   try:
    await self.evse.evse_handler()
    self._Z.removeState(1)
    self.errors &= ~1
   except Exception as e:
    self._Z.addState(1)
    self.errors |= 1
   _fo(b'gc')
   collect()
   await asyncio.sleep_ms(max(0, 1500 - self.evse._bB))
 async def _ar(self):
  tick = 0
  _dC = None
  while True:
   self.wdt.feed()
   try:
    now = time.ticks_ms()
    self._cZ += time.ticks_diff(now, self._aT)
    self._aT = now
    self.setting.config['ERRORS'] = str(self.errors)
    collect()
    tick += 1
    if tick >= 60:
     tick = 0
   except Exception as e:
    msg = str(e)
    if msg != _dC:
     _dC = msg
   await asyncio.sleep(1)
 def _cK(self):
  return {'uptime_s': self._cZ // 1000, 'reset_cause': self.reset_cause, 'last_step': self.last_step, 'last_run': self.last_run, 'idf_min_at_s': _low[1], 'idf_min_step': _fC(_low[2]), 'idf_min_python': _low[3], 'idf_min_web': _low[4], 'errors': self.errors, 'wattmeter_ok': self.wattmeter._bW(), 'evse_rs485': getattr(self.evse._ao, 'stats', None)}
 async def _ab(self):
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
  loop = asyncio.get_event_loop()
  loop.create_task(self._bJ())
  loop.create_task(self._cD())
  loop.create_task(self._ar())
  loop.create_task(self._bD())
  loop.create_task(self._G())
  loop.create_task(self._dE())
  loop.create_task(self._en())
  loop.create_task(self.webServerApp._aI())
  loop.create_task(self._bI())
  loop.create_task(self._ab())
  if self.modbus_tcp is not None:
   loop.create_task(self.modbus_tcp.run())
  loop.run_forever()
