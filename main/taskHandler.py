import sys
for _eR in ('bootloader', 'mip', 'requests', 'urequests'):
 sys.modules.pop(_eR, None)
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
_bc = (3, 4)
_bf = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for') and hasattr(asyncio, 'open_connection')
def _aP():
 try:
  import machine
  cause = machine.reset_cause()
 except Exception:
  return '?'
 for name in ('PWRON_RESET', 'HARD_RESET', 'WDT_RESET', 'DEEPSLEEP_RESET', 'SOFT_RESET'):
  if getattr(machine, name, None) == cause:
   return '{} ({})'.format(cause, name)
 return str(cause)
_dE = 'AP:'
_cX = 'sys:'
_cW = 'err:'
_cY = 'web:'
_rtc = RTC()
def _eP(step):
 try:
  _rtc.memory(step)
 except Exception:
  pass
def _bK():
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
    self._aC()
  _aE = wattmeterComInterface.Interface(9600, lock=Lock(200))
  evseInterface = evseComInterface.Interface(9600, lock=Lock(200))
  self.wattmeter = wattmeter.Wattmeter(_aE, self.setting)
  self.evse = evse.Evse(self.wattmeter, evseInterface, self.setting, wifi)
  self.webServerApp = webServerApp._aJ(wifi, self.wattmeter, self.evse, _aE, evseInterface, self.setting)
  self.reset_cause = _aP()
  self.last_step = _bK()
  self.webServerApp.mark = _eP
  self._cR = 0
  self._aQ = time.ticks_ms()
  self.webServerApp._ay = self._cC
  self.modbus_tcp = None
  if self.setting._bZ('sw,MODBUS-TCP', False):
   try:
    from main.modbus_tcp import _S
    self.modbus_tcp = _S(wattmeter_data=self.wattmeter._bQ.data, setting_data=self.setting.config, wifi=wifi, port=502)
   except Exception as e:
    import modbusTcp
    self.modbus_tcp = modbusTcp.Server(_aE, evseInterface)
  collect()
  self._d = False
  self.wdt = WDT(timeout=60000)
  self._X = ledHandler.ledHandler(21, 1, 2, 40)
  self._am = ledHandler.ledHandler(22, 1, 2, 20)
  self._ev = Pin(23, Pin.OUT)
  self.errors = 0
  self._R = 0
  self.wlan_ap = network.WLAN(network.AP_IF)
  try:
   network.WLAN(network.STA_IF).config(pm=network.WLAN.PM_NONE)
  except Exception as e:
   pass
  self._dM = 1200
  self._bk = 0
  self._bl = None
  self._dz()
 def _aC(self):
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
   _ak = self.wifiManager.wlan_sta.ifconfig()
  except Exception as e:
   pass
 async def _dT(self):
  while True:
   await self._am.ledHandler()
   await asyncio.sleep(0.1)
 async def _ds(self):
  while True:
   await self._X.ledHandler()
   await asyncio.sleep(0.1)
 async def _bz(self):
  while True:
   if self.wifiManager.isConnected() and self.wattmeter._cP == False:
    try:
     _eP(b'ntp')
     ntptime.host = '129.6.15.28'
     ntptime.settime()
     rtc = RTC()
     import utime
     _dY = utime.time()
     _af = int(self.setting.config['in,TIME-ZONE'])
     _dZ = _dY + _af * 3600
     _cf = utime.localtime(_dZ)
     if len(_cf) == 8:
      year, _fg, mday, hour, _ex, second, _ec, _ed = _cf
      rtc.datetime((year, _fg, mday, 0, hour, _ex, second, 0))
      self.wattmeter._cP = True
      self._X.removeState(16)
      self.errors &= ~16
     else:
      pass
    except Exception as e:
     self._X.addState(16)
     self.errors |= 16
   await asyncio.sleep(10)
   collect()
 def _x(self):
  ifconfig = self.wifiManager.wlan_sta.ifconfig()
  for index, name in ((0, 'STATIC_IP'), (1, 'MASK'), (2, 'GATEWAY'), (3, 'DNS')):
   if self.setting.config.get(name) != ifconfig[index]:
    self.setting.handle_configure(name, ifconfig[index])
 def _cc(self):
  try:
   return bool(self.wlan_ap.active())
  except Exception as e:
   return None
 def _dz(self):
  try:
   self.wlan_ap.active(True)
  except Exception as e:
   return
  try:
   self.wlan_ap.config(essid=self.wifiManager.ap_ssid, password=self.wifiManager.ap_password, authmode=self.wifiManager.ap_authmode)
  except Exception as e:
   self._cQ()
 def _cQ(self):
  try:
   self.wlan_ap.active(False)
  except Exception as e:
   pass
 def _cj(self, enabled):
  if enabled:
   self._am.addState(1)
  else:
   self._am.removeState(1)
  current = self._cc()
  if current == enabled:
   self._bl = enabled
   self._bk = 0
   return
  if current is None and self._bl == enabled:
   return
  if enabled:
   self._dz()
  else:
   self._cQ()
  current = self._cc()
  if current is None:
   self._bl = enabled
   self._bk = 0
  elif current == enabled:
   self._bl = enabled
   self._bk = 0
  else:
   self._bk += 1
   if self._bk == 1 or self._bk % 60 == 0:
    pass
 async def _cv(self):
  while True:
   try:
    if self._dM > 0:
     self._dM -= 1
    _bO = self.setting._bZ('sw,Wi-Fi AP', True)
    self._cj(_bO or self._dM > 0)
   except Exception as e:
    pass
   await asyncio.sleep(1)
 def _ck(self):
  if self.wifiManager.isConnected():
   try:
    return self.wifiManager.wlan_sta.ifconfig()[0]
   except Exception as e:
    return None
  if self._cc():
   return '192.168.4.1'
  return None
 def _cd(self):
  try:
   for state in self.evse._bQ.data['EV_STATE']:
    if state in _bc:
     return True
  except Exception as e:
   pass
  return False
 async def _P(self):
  start = time.ticks_ms()
  await asyncio.sleep_ms(200)
  return time.ticks_diff(time.ticks_ms(), start) - 200 < 2000
 async def _dB(self):
  ip = self._ck()
  if ip is None:
   return None
  writer = None
  try:
   reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, self.webServerApp.port), 20)
   writer.write(b'GET /getEspID HTTP/1.0\r\n\r\n')
   await asyncio.wait_for(writer.drain(), 20)
   response = await asyncio.wait_for(reader.read(15), 20)
   ok = response is not None and response.startswith(b'HTTP/')
   _dP = 0
   while _dP < 1024:
    rest = await asyncio.wait_for(reader.read(128), 20)
    if not rest:
     break
    _dP += len(rest)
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
 async def _bE(self):
  if not _bf:
   return
  fails = 0
  _ez = False
  await asyncio.sleep(300)
  while True:
   _eP(b'probe')
   try:
    ok = await self._dB()
    if ok is None:
     pass
    elif ok:
     fails = 0
     _ez = True
    elif not await self._P():
     fails = fails - 1 if fails > 0 else 0
    else:
     fails += 1
     if fails >= 8:
      fails = 8
      if not _ez:
       pass
      elif self._cd():
       pass
      else:
       await asyncio.sleep(1)
       reset()
   except Exception as e:
    pass
   await asyncio.sleep(60)
 async def _bF(self):
  while True:
   _eP(b'wifi')
   try:
    if self.wifiManager.isConnected():
     if self.setting.config['DHCP'] == '0' and (not self._Q):
      self._aC()
     elif self.setting.config['DHCP'] == '1':
      self._x()
     self._am.addState(2)
     if not self._d:
      self._d = True
    else:
     self._Q = False
     self._am.removeState(2)
     if len(self.wifiManager.read_profiles()) != 0:
      if self._R > 30:
       self._R = 0
       result = await self.wifiManager.get_connection()
       if result:
        self._d = False
      self._R = self._R + 1
    self._X.removeState(8)
    self.errors &= ~8
   except Exception as e:
    self._X.addState(8)
    self.errors |= 8
   collect()
   await asyncio.sleep(2)
 async def _F(self):
  while True:
   _eP(b'watt')
   try:
    await self.wattmeter._I()
    self._X.removeState(2)
    self.errors &= ~2
   except Exception as e:
    self._X.addState(2)
    self.errors |= 2
   _eP(b'evse')
   try:
    await self.evse.evse_handler()
    self._X.removeState(1)
    self.errors &= ~1
   except Exception as e:
    self._X.addState(1)
    self.errors |= 1
   _eP(b'gc')
   collect()
   await asyncio.sleep_ms(max(0, 1500 - self.evse._bx))
 async def _ao(self):
  tick = 0
  _dq = None
  while True:
   self.wdt.feed()
   try:
    now = time.ticks_ms()
    self._cR += time.ticks_diff(now, self._aQ)
    self._aQ = now
    self.setting.config['ERRORS'] = str(self.errors)
    collect()
    tick += 1
    if tick >= 60:
     tick = 0
   except Exception as e:
    msg = str(e)
    if msg != _dq:
     _dq = msg
   await asyncio.sleep(1)
 def _cC(self):
  return {'uptime_s': self._cR // 1000, 'reset_cause': self.reset_cause, 'last_step': self.last_step, 'errors': self.errors, 'wattmeter_ok': self.wattmeter._bR(), 'evse_rs485': getattr(self.evse._al, 'stats', None)}
 async def _Z(self):
  while True:
   try:
    if self.wifiManager.isConnected():
     collect()
     _eP(b'lan')
     from main import meter_lan
     await meter_lan.respond(self.wifiManager, self.setting, self.wattmeter)
   except Exception as e:
    pass
   await asyncio.sleep(5)
 def mainTaskHandlerRun(self):
  loop = asyncio.get_event_loop()
  loop.create_task(self._bF())
  loop.create_task(self._cv())
  loop.create_task(self._ao())
  loop.create_task(self._bz())
  loop.create_task(self._F())
  loop.create_task(self._ds())
  loop.create_task(self._dT())
  loop.create_task(self.webServerApp._aF())
  loop.create_task(self._bE())
  loop.create_task(self._Z())
  if self.modbus_tcp is not None:
   loop.create_task(self.modbus_tcp.run())
  loop.run_forever()
