import sys
for _eM in ('bootloader', 'mip', 'requests', 'urequests'):
 sys.modules.pop(_eM, None)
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
_ba = (3, 4)
_bd = hasattr(asyncio, 'Loop') and hasattr(asyncio, 'wait_for') and hasattr(asyncio, 'open_connection')
def _aN():
 try:
  import machine
  cause = machine.reset_cause()
 except Exception:
  return '?'
 for name in ('PWRON_RESET', 'HARD_RESET', 'WDT_RESET', 'DEEPSLEEP_RESET', 'SOFT_RESET'):
  if getattr(machine, name, None) == cause:
   return '{} ({})'.format(cause, name)
 return str(cause)
_dC = 'AP:'
_cV = 'sys:'
_cU = 'err:'
_cW = 'web:'
_rtc = RTC()
def _eK(step):
 try:
  _rtc.memory(step)
 except Exception:
  pass
def _bI():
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
    self._aB()
  _aD = wattmeterComInterface.Interface(9600, lock=Lock(200))
  evseInterface = evseComInterface.Interface(9600, lock=Lock(200))
  self.wattmeter = wattmeter.Wattmeter(_aD, self.setting)
  self.evse = evse.Evse(self.wattmeter, evseInterface, self.setting, wifi)
  self.webServerApp = webServerApp._aI(wifi, self.wattmeter, self.evse, _aD, evseInterface, self.setting)
  self.reset_cause = _aN()
  self.last_step = _bI()
  self.webServerApp.mark = _eK
  self._cP = 0
  self._aO = time.ticks_ms()
  self.webServerApp._ax = self._cA
  self.modbus_tcp = None
  if self.setting._bX('sw,MODBUS-TCP', False):
   try:
    from main.modbus_tcp import _S
    self.modbus_tcp = _S(wattmeter_data=self.wattmeter._bO.data, setting_data=self.setting.config, wifi=wifi, port=502)
   except Exception as e:
    import modbusTcp
    self.modbus_tcp = modbusTcp.Server(_aD, evseInterface)
  collect()
  self._d = False
  self.wdt = WDT(timeout=60000)
  self._W = ledHandler.ledHandler(21, 1, 2, 40)
  self._al = ledHandler.ledHandler(22, 1, 2, 20)
  self._eq = Pin(23, Pin.OUT)
  self.errors = 0
  self._R = 0
  self.wlan_ap = network.WLAN(network.AP_IF)
  self._dK = 1200
  self._bi = 0
  self._bj = None
  self._dx()
 def _aB(self):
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
   _aj = self.wifiManager.wlan_sta.ifconfig()
  except Exception as e:
   pass
 async def _dR(self):
  while True:
   await self._al.ledHandler()
   await asyncio.sleep(0.1)
 async def _dq(self):
  while True:
   await self._W.ledHandler()
   await asyncio.sleep(0.1)
 async def _bx(self):
  while True:
   if self.wifiManager.isConnected() and self.wattmeter._cN == False:
    try:
     _eK(b'ntp')
     ntptime.host = '129.6.15.28'
     ntptime.settime()
     rtc = RTC()
     import utime
     _dW = utime.time()
     _ae = int(self.setting.config['in,TIME-ZONE'])
     _dX = _dW + _ae * 3600
     _cd = utime.localtime(_dX)
     if len(_cd) == 8:
      year, _fb, mday, hour, _es, second, _ea, _eb = _cd
      rtc.datetime((year, _fb, mday, 0, hour, _es, second, 0))
      self.wattmeter._cN = True
      self._W.removeState(16)
      self.errors &= ~16
     else:
      pass
    except Exception as e:
     self._W.addState(16)
     self.errors |= 16
   await asyncio.sleep(10)
   collect()
 def _x(self):
  ifconfig = self.wifiManager.wlan_sta.ifconfig()
  for index, name in ((0, 'STATIC_IP'), (1, 'MASK'), (2, 'GATEWAY'), (3, 'DNS')):
   if self.setting.config.get(name) != ifconfig[index]:
    self.setting.handle_configure(name, ifconfig[index])
 def _ca(self):
  try:
   return bool(self.wlan_ap.active())
  except Exception as e:
   return None
 def _dx(self):
  try:
   self.wlan_ap.active(True)
  except Exception as e:
   return
  try:
   self.wlan_ap.config(essid=self.wifiManager.ap_ssid, password=self.wifiManager.ap_password, authmode=self.wifiManager.ap_authmode)
  except Exception as e:
   self._cO()
 def _cO(self):
  try:
   self.wlan_ap.active(False)
  except Exception as e:
   pass
 def _ch(self, enabled):
  if enabled:
   self._al.addState(1)
  else:
   self._al.removeState(1)
  current = self._ca()
  if current == enabled:
   self._bj = enabled
   self._bi = 0
   return
  if current is None and self._bj == enabled:
   return
  if enabled:
   self._dx()
  else:
   self._cO()
  current = self._ca()
  if current is None:
   self._bj = enabled
   self._bi = 0
  elif current == enabled:
   self._bj = enabled
   self._bi = 0
  else:
   self._bi += 1
   if self._bi == 1 or self._bi % 60 == 0:
    pass
 async def _ct(self):
  while True:
   try:
    if self._dK > 0:
     self._dK -= 1
    _bM = self.setting._bX('sw,Wi-Fi AP', True)
    self._ch(_bM or self._dK > 0)
   except Exception as e:
    pass
   await asyncio.sleep(1)
 def _ci(self):
  if self.wifiManager.isConnected():
   try:
    return self.wifiManager.wlan_sta.ifconfig()[0]
   except Exception as e:
    return None
  if self._ca():
   return '192.168.4.1'
  return None
 def _cb(self):
  try:
   for state in self.evse._bO.data['EV_STATE']:
    if state in _ba:
     return True
  except Exception as e:
   pass
  return False
 async def _P(self):
  start = time.ticks_ms()
  await asyncio.sleep_ms(200)
  return time.ticks_diff(time.ticks_ms(), start) - 200 < 2000
 async def _dz(self):
  ip = self._ci()
  if ip is None:
   return None
  writer = None
  try:
   reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, self.webServerApp.port), 20)
   writer.write(b'GET /getEspID HTTP/1.0\r\n\r\n')
   await asyncio.wait_for(writer.drain(), 20)
   response = await asyncio.wait_for(reader.read(15), 20)
   ok = response is not None and response.startswith(b'HTTP/')
   _dN = 0
   while _dN < 1024:
    rest = await asyncio.wait_for(reader.read(128), 20)
    if not rest:
     break
    _dN += len(rest)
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
 async def _bC(self):
  if not _bd:
   return
  fails = 0
  _eu = False
  await asyncio.sleep(300)
  while True:
   _eK(b'probe')
   try:
    ok = await self._dz()
    if ok is None:
     pass
    elif ok:
     fails = 0
     _eu = True
    elif not await self._P():
     fails = fails - 1 if fails > 0 else 0
    else:
     fails += 1
     if fails >= 8:
      fails = 8
      if not _eu:
       pass
      elif self._cb():
       pass
      else:
       await asyncio.sleep(1)
       reset()
   except Exception as e:
    pass
   await asyncio.sleep(60)
 async def _bD(self):
  while True:
   _eK(b'wifi')
   try:
    if self.wifiManager.isConnected():
     if self.setting.config['DHCP'] == '0' and (not self._Q):
      self._aB()
     elif self.setting.config['DHCP'] == '1':
      self._x()
     self._al.addState(2)
     if not self._d:
      self._d = True
    else:
     self._Q = False
     self._al.removeState(2)
     if len(self.wifiManager.read_profiles()) != 0:
      if self._R > 30:
       self._R = 0
       result = await self.wifiManager.get_connection()
       if result:
        self._d = False
      self._R = self._R + 1
    self._W.removeState(8)
    self.errors &= ~8
   except Exception as e:
    self._W.addState(8)
    self.errors |= 8
   collect()
   await asyncio.sleep(2)
 async def _F(self):
  while True:
   _eK(b'watt')
   try:
    await self.wattmeter._I()
    self._W.removeState(2)
    self.errors &= ~2
   except Exception as e:
    self._W.addState(2)
    self.errors |= 2
   _eK(b'evse')
   try:
    await self.evse.evse_handler()
    self._W.removeState(1)
    self.errors &= ~1
   except Exception as e:
    self._W.addState(1)
    self.errors |= 1
   _eK(b'gc')
   collect()
   await asyncio.sleep_ms(max(0, 1500 - self.evse._bu))
 async def _an(self):
  tick = 0
  _do = None
  while True:
   self.wdt.feed()
   try:
    now = time.ticks_ms()
    self._cP += time.ticks_diff(now, self._aO)
    self._aO = now
    self.setting.config['ERRORS'] = str(self.errors)
    collect()
    tick += 1
    if tick >= 60:
     tick = 0
   except Exception as e:
    msg = str(e)
    if msg != _do:
     _do = msg
   await asyncio.sleep(1)
 def _cA(self):
  return {'uptime_s': self._cP // 1000, 'reset_cause': self.reset_cause, 'last_step': self.last_step, 'errors': self.errors, 'wattmeter_ok': self.wattmeter._bP(), 'evse_rs485': getattr(self.evse._ak, 'stats', None)}
 async def _Y(self):
  while True:
   try:
    if self.wifiManager.isConnected():
     collect()
     _eK(b'lan')
     from main import meter_lan
     await meter_lan.respond(self.wifiManager, self.setting, self.wattmeter)
   except Exception as e:
    pass
   await asyncio.sleep(5)
 def mainTaskHandlerRun(self):
  loop = asyncio.get_event_loop()
  loop.create_task(self._bD())
  loop.create_task(self._ct())
  loop.create_task(self._an())
  loop.create_task(self._bx())
  loop.create_task(self._F())
  loop.create_task(self._dq())
  loop.create_task(self._dR())
  loop.create_task(self.webServerApp._aE())
  loop.create_task(self._bC())
  loop.create_task(self._Y())
  if self.modbus_tcp is not None:
   loop.create_task(self.modbus_tcp.run())
  loop.run_forever()
