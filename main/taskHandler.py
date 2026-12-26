import sys
for _fh in ('bootloader', 'mip', 'requests', 'urequests'):
 sys.modules.pop(_fh, None)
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
_bg = (3, 4)
_bj = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for') and hasattr(asyncio, 'open_connection')
def _aT():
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
_df = 'sys:'
_de = 'err:'
_dg = 'web:'
_rtc = RTC()
def _ff(step):
 try:
  _rtc.memory(step)
 except Exception:
  pass
def _bQ():
 try:
  return str(bytes(_rtc.memory())[:16], 'ascii')
 except Exception:
  return '?'
class TaskHandler:
 def __init__(self, wifi):
  self.setting = __config__.Config()
  self.setting.getConfig()
  self.wifiManager = wifi
  self._S = False
  if self.setting.config['DHCP'] == '0':
   if self.wifiManager.isConnected():
    self._aG()
  _aI = wattmeterComInterface.Interface(9600, lock=Lock(200))
  evseInterface = evseComInterface.Interface(9600, lock=Lock(200))
  self.wattmeter = wattmeter.Wattmeter(_aI, self.setting)
  self.evse = evse.Evse(self.wattmeter, evseInterface, self.setting, wifi)
  self.webServerApp = webServerApp._aN(wifi, self.wattmeter, self.evse, _aI, evseInterface, self.setting)
  self.reset_cause = _aT()
  self.last_step = _bQ()
  self.webServerApp.mark = _ff
  self._cZ = 0
  self._aU = time.ticks_ms()
  self.webServerApp._aC = self._cK
  self.modbus_tcp = None
  if self.setting._cg('sw,MODBUS-TCP', False):
   try:
    from main.modbus_tcp import _U
    self.modbus_tcp = _U(wattmeter_data=self.wattmeter._bX.data, setting_data=self.setting.config, wifi=wifi, port=502)
   except Exception as e:
    import modbusTcp
    self.modbus_tcp = modbusTcp.Server(_aI, evseInterface)
  collect()
  self._d = False
  self.wdt = WDT(timeout=60000)
  self._aa = ledHandler.ledHandler(21, 1, 2, 40)
  self._aq = ledHandler.ledHandler(22, 1, 2, 20)
  self._eL = Pin(23, Pin.OUT)
  self.errors = 0
  self._T = 0
  self.wlan_ap = network.WLAN(network.AP_IF)
  try:
   network.WLAN(network.STA_IF).config(pm=network.WLAN.PM_NONE)
  except Exception as e:
   pass
  self._dZ = 1200
  self._bp = 0
  self._bq = None
  self._dK()
 def _aG(self):
  try:
   ssid = self.wifiManager.wlan_sta.config('essid')
   pwd = ''
   profiles = self.wifiManager.read_profiles()
   if ssid in profiles:
    pwd = profiles[ssid]
   self.wifiManager.disconnect()
   self.wifiManager.wlan_sta.ifconfig((self.setting.config['STATIC_IP'], self.setting.config['MASK'], self.setting.config['GATEWAY'], self.setting.config['DNS']))
   self.wifiManager.wlan_sta.connect(ssid, pwd)
   self._S = True
   _ao = self.wifiManager.wlan_sta.ifconfig()
  except Exception as e:
   pass
 async def _eg(self):
  while True:
   await self._aq.ledHandler()
   await asyncio.sleep(0.1)
 async def _dC(self):
  while True:
   await self._aa.ledHandler()
   await asyncio.sleep(0.1)
 async def _bE(self):
  while True:
   if self.wifiManager.isConnected() and self.wattmeter._cX == False:
    try:
     _ff(b'ntp')
     ntptime.host = '129.6.15.28'
     ntptime.settime()
     rtc = RTC()
     import utime
     _em = utime.time()
     _ai = int(self.setting.config['in,TIME-ZONE'])
     _en = _em + _ai * 3600
     _cm = utime.localtime(_en)
     if len(_cm) == 8:
      year, _fw, mday, hour, _eN, second, _eq, _er = _cm
      rtc.datetime((year, _fw, mday, 0, hour, _eN, second, 0))
      self.wattmeter._cX = True
      self._aa.removeState(16)
      self.errors &= ~16
     else:
      pass
    except Exception as e:
     self._aa.addState(16)
     self.errors |= 16
   await asyncio.sleep(10)
   collect()
 def _y(self):
  ifconfig = self.wifiManager.wlan_sta.ifconfig()
  for index, name in ((0, 'STATIC_IP'), (1, 'MASK'), (2, 'GATEWAY'), (3, 'DNS')):
   if self.setting.config.get(name) != ifconfig[index]:
    self.setting.handle_configure(name, ifconfig[index])
 def _cj(self):
  try:
   return bool(self.wlan_ap.active())
  except Exception as e:
   return None
 def _dK(self):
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
 def _cq(self, enabled):
  if enabled:
   self._aq.addState(1)
  else:
   self._aq.removeState(1)
  current = self._cj()
  if current == enabled:
   self._bq = enabled
   self._bp = 0
   return
  if current is None and self._bq == enabled:
   return
  if enabled:
   self._dK()
  else:
   self._cY()
  current = self._cj()
  if current is None:
   self._bq = enabled
   self._bp = 0
  elif current == enabled:
   self._bq = enabled
   self._bp = 0
  else:
   self._bp += 1
   if self._bp == 1 or self._bp % 60 == 0:
    pass
 async def _cD(self):
  while True:
   try:
    if self._dZ > 0:
     self._dZ -= 1
    _bV = self.setting._cg('sw,Wi-Fi AP', True)
    self._cq(_bV or self._dZ > 0)
   except Exception as e:
    pass
   await asyncio.sleep(1)
 def _cr(self):
  if self.wifiManager.isConnected():
   try:
    return self.wifiManager.wlan_sta.ifconfig()[0]
   except Exception as e:
    return None
  if self._cj():
   return '192.168.4.1'
  return None
 def _ck(self):
  try:
   for state in self.evse._bX.data['EV_STATE']:
    if state in _bg:
     return True
  except Exception as e:
   pass
  return False
 async def _R(self):
  start = time.ticks_ms()
  await asyncio.sleep_ms(200)
  return time.ticks_diff(time.ticks_ms(), start) - 200 < 2000
 async def _dM(self):
  ip = self._cr()
  if ip is None:
   return None
  writer = None
  try:
   reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, self.webServerApp.port), 20)
   writer.write(b'GET /getEspID HTTP/1.0\r\n\r\n')
   await asyncio.wait_for(writer.drain(), 20)
   response = await asyncio.wait_for(reader.read(15), 20)
   ok = response is not None and response.startswith(b'HTTP/')
   _ec = 0
   while _ec < 1024:
    rest = await asyncio.wait_for(reader.read(128), 20)
    if not rest:
     break
    _ec += len(rest)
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
 async def _bJ(self):
  if not _bj:
   return
  fails = 0
  _eP = False
  await asyncio.sleep(300)
  while True:
   _ff(b'probe')
   try:
    ok = await self._dM()
    if ok is None:
     pass
    elif ok:
     fails = 0
     _eP = True
    elif not await self._R():
     fails = fails - 1 if fails > 0 else 0
    else:
     fails += 1
     if fails >= 8:
      fails = 8
      if not _eP:
       pass
      elif self._ck():
       pass
      else:
       await asyncio.sleep(1)
       reset()
   except Exception as e:
    pass
   await asyncio.sleep(60)
 async def _bK(self):
  while True:
   _ff(b'wifi')
   try:
    if self.wifiManager.isConnected():
     if self.setting.config['DHCP'] == '0' and (not self._S):
      self._aG()
     elif self.setting.config['DHCP'] == '1':
      self._y()
     self._aq.addState(2)
     if not self._d:
      self._d = True
    else:
     self._S = False
     self._aq.removeState(2)
     if len(self.wifiManager.read_profiles()) != 0:
      if self._T > 30:
       self._T = 0
       result = await self.wifiManager.get_connection()
       if result:
        self._d = False
      self._T = self._T + 1
    self._aa.removeState(8)
    self.errors &= ~8
   except Exception as e:
    self._aa.addState(8)
    self.errors |= 8
   collect()
   await asyncio.sleep(2)
 async def _H(self):
  while True:
   _ff(b'watt')
   try:
    await self.wattmeter._K()
    self._aa.removeState(2)
    self.errors &= ~2
   except Exception as e:
    self._aa.addState(2)
    self.errors |= 2
   _ff(b'evse')
   try:
    await self.evse.evse_handler()
    self._aa.removeState(1)
    self.errors &= ~1
   except Exception as e:
    self._aa.addState(1)
    self.errors |= 1
   _ff(b'gc')
   collect()
   await asyncio.sleep_ms(max(0, 1500 - self.evse._bC))
 async def _as(self):
  tick = 0
  _dA = None
  while True:
   self.wdt.feed()
   try:
    now = time.ticks_ms()
    self._cZ += time.ticks_diff(now, self._aU)
    self._aU = now
    self.setting.config['ERRORS'] = str(self.errors)
    collect()
    tick += 1
    if tick >= 60:
     tick = 0
   except Exception as e:
    msg = str(e)
    if msg != _dA:
     _dA = msg
   await asyncio.sleep(1)
 def _cK(self):
  return {'uptime_s': self._cZ // 1000, 'reset_cause': self.reset_cause, 'last_step': self.last_step, 'errors': self.errors, 'wattmeter_ok': self.wattmeter._bY(), 'evse_rs485': getattr(self.evse._ap, 'stats', None)}
 async def _ac(self):
  while True:
   try:
    if self.wifiManager.isConnected():
     collect()
     _ff(b'lan')
     from main import meter_lan
     await meter_lan.respond(self.wifiManager, self.setting, self.wattmeter)
   except Exception as e:
    pass
   await asyncio.sleep(5)
 def mainTaskHandlerRun(self):
  loop = asyncio.get_event_loop()
  loop.create_task(self._bK())
  loop.create_task(self._cD())
  loop.create_task(self._as())
  loop.create_task(self._bE())
  loop.create_task(self._H())
  loop.create_task(self._dC())
  loop.create_task(self._eg())
  loop.create_task(self.webServerApp._aJ())
  loop.create_task(self._bJ())
  loop.create_task(self._ac())
  if self.modbus_tcp is not None:
   loop.create_task(self.modbus_tcp.run())
  loop.run_forever()
