import sys
for _eW in ('bootloader', 'mip', 'requests', 'urequests'):
 sys.modules.pop(_eW, None)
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
from gc import mem_free, collect
from machine import Pin, WDT, RTC, reset
from main import webServerApp
from main import wattmeter
from main import evse
from main import __config__
collect()
_bd = (3, 4)
_bg = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for') and hasattr(asyncio, 'open_connection')
def _aQ():
 try:
  import machine
  cause = machine.reset_cause()
 except Exception:
  return '?'
 for name in ('PWRON_RESET', 'HARD_RESET', 'WDT_RESET', 'DEEPSLEEP_RESET', 'SOFT_RESET'):
  if getattr(machine, name, None) == cause:
   return '{} ({})'.format(cause, name)
 return str(cause)
_dH = 'AP:'
_cZ = 'sys:'
_cY = 'err:'
_da = 'web:'
_rtc = RTC()
def _eU(step):
 try:
  _rtc.memory(step)
 except Exception:
  pass
def _bM():
 try:
  return str(bytes(_rtc.memory())[:16], 'ascii')
 except Exception:
  return '?'
class TaskHandler:
 def __init__(self, wifi):
  self.setting = __config__.Config()
  self.setting.getConfig()
  self.wifiManager = wifi
  self._Q = False
  if self.setting.config['DHCP'] == '0':
   if self.wifiManager.isConnected():
    self._aD()
  _aF = wattmeterComInterface.Interface(9600, lock=Lock(200))
  evseInterface = evseComInterface.Interface(9600, lock=Lock(200))
  self.wattmeter = wattmeter.Wattmeter(_aF, self.setting)
  self.evse = evse.Evse(self.wattmeter, evseInterface, self.setting, wifi)
  self.webServerApp = webServerApp._aK(wifi, self.wattmeter, self.evse, _aF, evseInterface, self.setting)
  self.reset_cause = _aQ()
  self.last_step = _bM()
  self.webServerApp.mark = _eU
  self._cT = 0
  self._aR = time.ticks_ms()
  self.webServerApp._az = self._cE
  self.modbus_tcp = None
  if self.setting._cb('sw,MODBUS-TCP', False):
   try:
    from main.modbus_tcp import _S
    self.modbus_tcp = _S(wattmeter_data=self.wattmeter._bS.data, setting_data=self.setting.config, wifi=wifi, port=502)
   except Exception as e:
    import modbusTcp
    self.modbus_tcp = modbusTcp.Server(_aF, evseInterface)
  collect()
  self._d = False
  self.wdt = WDT(timeout=60000)
  self._Y = ledHandler.ledHandler(21, 1, 2, 40)
  self._an = ledHandler.ledHandler(22, 1, 2, 20)
  self._eA = Pin(23, Pin.OUT)
  self.errors = 0
  self._R = 0
  self.wlan_ap = network.WLAN(network.AP_IF)
  try:
   network.WLAN(network.STA_IF).config(pm=network.WLAN.PM_NONE)
  except Exception as e:
   pass
  self._dQ = 1200
  self._bl = 0
  self._bm = None
  self._dC()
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
   self._Q = True
   _al = self.wifiManager.wlan_sta.ifconfig()
  except Exception as e:
   pass
 async def _dX(self):
  while True:
   await self._an.ledHandler()
   await asyncio.sleep(0.1)
 async def _du(self):
  while True:
   await self._Y.ledHandler()
   await asyncio.sleep(0.1)
 async def _bA(self):
  while True:
   if self.wifiManager.isConnected() and self.wattmeter._cR == False:
    try:
     _eU(b'ntp')
     ntptime.host = '129.6.15.28'
     ntptime.settime()
     rtc = RTC()
     import utime
     _ec = utime.time()
     _ag = int(self.setting.config['in,TIME-ZONE'])
     _ed = _ec + _ag * 3600
     _ch = utime.localtime(_ed)
     if len(_ch) == 8:
      year, _fl, mday, hour, _eC, second, _eg, _eh = _ch
      rtc.datetime((year, _fl, mday, 0, hour, _eC, second, 0))
      self.wattmeter._cR = True
      self._Y.removeState(16)
      self.errors &= ~16
     else:
      pass
    except Exception as e:
     self._Y.addState(16)
     self.errors |= 16
   await asyncio.sleep(10)
   collect()
 def _x(self):
  ifconfig = self.wifiManager.wlan_sta.ifconfig()
  for index, name in ((0, 'STATIC_IP'), (1, 'MASK'), (2, 'GATEWAY'), (3, 'DNS')):
   if self.setting.config.get(name) != ifconfig[index]:
    self.setting.handle_configure(name, ifconfig[index])
 def _ce(self):
  try:
   return bool(self.wlan_ap.active())
  except Exception as e:
   return None
 def _dC(self):
  try:
   self.wlan_ap.active(True)
  except Exception as e:
   return
  try:
   self.wlan_ap.config(essid=self.wifiManager.ap_ssid, password=self.wifiManager.ap_password, authmode=self.wifiManager.ap_authmode)
  except Exception as e:
   self._cS()
 def _cS(self):
  try:
   self.wlan_ap.active(False)
  except Exception as e:
   pass
 def _cl(self, enabled):
  if enabled:
   self._an.addState(1)
  else:
   self._an.removeState(1)
  current = self._ce()
  if current == enabled:
   self._bm = enabled
   self._bl = 0
   return
  if current is None and self._bm == enabled:
   return
  if enabled:
   self._dC()
  else:
   self._cS()
  current = self._ce()
  if current is None:
   self._bm = enabled
   self._bl = 0
  elif current == enabled:
   self._bm = enabled
   self._bl = 0
  else:
   self._bl += 1
   if self._bl == 1 or self._bl % 60 == 0:
    pass
 async def _cx(self):
  while True:
   try:
    if self._dQ > 0:
     self._dQ -= 1
    _bQ = self.setting._cb('sw,Wi-Fi AP', True)
    self._cl(_bQ or self._dQ > 0)
   except Exception as e:
    pass
   await asyncio.sleep(1)
 def _cm(self):
  if self.wifiManager.isConnected():
   try:
    return self.wifiManager.wlan_sta.ifconfig()[0]
   except Exception as e:
    return None
  if self._ce():
   return '192.168.4.1'
  return None
 def _cf(self):
  try:
   for state in self.evse._bS.data['EV_STATE']:
    if state in _bd:
     return True
  except Exception as e:
   pass
  return False
 async def _P(self):
  start = time.ticks_ms()
  await asyncio.sleep_ms(200)
  return time.ticks_diff(time.ticks_ms(), start) - 200 < 2000
 async def _dE(self):
  ip = self._cm()
  if ip is None:
   return None
  writer = None
  try:
   reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, self.webServerApp.port), 20)
   writer.write(b'GET /getEspID HTTP/1.0\r\n\r\n')
   await asyncio.wait_for(writer.drain(), 20)
   response = await asyncio.wait_for(reader.read(15), 20)
   ok = response is not None and response.startswith(b'HTTP/')
   _dT = 0
   while _dT < 1024:
    rest = await asyncio.wait_for(reader.read(128), 20)
    if not rest:
     break
    _dT += len(rest)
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
 async def _bF(self):
  if not _bg:
   return
  fails = 0
  _eE = False
  await asyncio.sleep(300)
  while True:
   _eU(b'probe')
   try:
    ok = await self._dE()
    if ok is None:
     pass
    elif ok:
     fails = 0
     _eE = True
    elif not await self._P():
     fails = fails - 1 if fails > 0 else 0
    else:
     fails += 1
     if fails >= 8:
      fails = 8
      if not _eE:
       pass
      elif self._cf():
       pass
      else:
       await asyncio.sleep(1)
       reset()
   except Exception as e:
    pass
   await asyncio.sleep(60)
 async def _bG(self):
  while True:
   _eU(b'wifi')
   try:
    if self.wifiManager.isConnected():
     if self.setting.config['DHCP'] == '0' and (not self._Q):
      self._aD()
     elif self.setting.config['DHCP'] == '1':
      self._x()
     self._an.addState(2)
     if not self._d:
      self._d = True
    else:
     self._Q = False
     self._an.removeState(2)
     if len(self.wifiManager.read_profiles()) != 0:
      if self._R > 30:
       self._R = 0
       result = await self.wifiManager.get_connection()
       if result:
        self._d = False
      self._R = self._R + 1
    self._Y.removeState(8)
    self.errors &= ~8
   except Exception as e:
    self._Y.addState(8)
    self.errors |= 8
   collect()
   await asyncio.sleep(2)
 async def _F(self):
  while True:
   _eU(b'watt')
   try:
    await self.wattmeter._I()
    self._Y.removeState(2)
    self.errors &= ~2
   except Exception as e:
    self._Y.addState(2)
    self.errors |= 2
   _eU(b'evse')
   try:
    await self.evse.evse_handler()
    self._Y.removeState(1)
    self.errors &= ~1
   except Exception as e:
    self._Y.addState(1)
    self.errors |= 1
   _eU(b'gc')
   collect()
   await asyncio.sleep_ms(max(0, 1500 - self.evse._by))
 async def _ap(self):
  tick = 0
  _ds = None
  while True:
   self.wdt.feed()
   try:
    now = time.ticks_ms()
    self._cT += time.ticks_diff(now, self._aR)
    self._aR = now
    self.setting.config['ERRORS'] = str(self.errors)
    collect()
    tick += 1
    if tick >= 60:
     tick = 0
   except Exception as e:
    msg = str(e)
    if msg != _ds:
     _ds = msg
   await asyncio.sleep(1)
 def _cE(self):
  return {'uptime_s': self._cT // 1000, 'reset_cause': self.reset_cause, 'last_step': self.last_step, 'errors': self.errors, 'wattmeter_ok': self.wattmeter._bT(), 'evse_rs485': getattr(self.evse._am, 'stats', None)}
 async def _aa(self):
  while True:
   try:
    if self.wifiManager.isConnected():
     collect()
     _eU(b'lan')
     from main import meter_lan
     await meter_lan.respond(self.wifiManager, self.setting, self.wattmeter)
   except Exception as e:
    pass
   await asyncio.sleep(5)
 def mainTaskHandlerRun(self):
  loop = asyncio.get_event_loop()
  loop.create_task(self._bG())
  loop.create_task(self._cx())
  loop.create_task(self._ap())
  loop.create_task(self._bA())
  loop.create_task(self._F())
  loop.create_task(self._du())
  loop.create_task(self._dX())
  loop.create_task(self.webServerApp._aG())
  loop.create_task(self._bF())
  loop.create_task(self._aa())
  if self.modbus_tcp is not None:
   loop.create_task(self.modbus_tcp.run())
  loop.run_forever()
