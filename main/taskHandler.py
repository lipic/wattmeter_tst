import sys
for _fc in ('bootloader', 'mip', 'requests', 'urequests'):
 sys.modules.pop(_fc, None)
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
_dM = 'AP:'
_dc = 'sys:'
_db = 'err:'
_dd = 'web:'
_rtc = RTC()
def _fa(step):
 try:
  _rtc.memory(step)
 except Exception:
  pass
def _bO():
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
    self._aF()
  _aH = wattmeterComInterface.Interface(9600, lock=Lock(200))
  evseInterface = evseComInterface.Interface(9600, lock=Lock(200))
  self.wattmeter = wattmeter.Wattmeter(_aH, self.setting)
  self.evse = evse.Evse(self.wattmeter, evseInterface, self.setting, wifi)
  self.webServerApp = webServerApp._aM(wifi, self.wattmeter, self.evse, _aH, evseInterface, self.setting)
  self.reset_cause = _aS()
  self.last_step = _bO()
  self.webServerApp.mark = _fa
  self._cW = 0
  self._aT = time.ticks_ms()
  self.webServerApp._aB = self._cH
  self.modbus_tcp = None
  if self.setting._cd('sw,MODBUS-TCP', False):
   try:
    from main.modbus_tcp import _U
    self.modbus_tcp = _U(wattmeter_data=self.wattmeter._bU.data, setting_data=self.setting.config, wifi=wifi, port=502)
   except Exception as e:
    import modbusTcp
    self.modbus_tcp = modbusTcp.Server(_aH, evseInterface)
  collect()
  self._d = False
  self.wdt = WDT(timeout=60000)
  self._aa = ledHandler.ledHandler(21, 1, 2, 40)
  self._ap = ledHandler.ledHandler(22, 1, 2, 20)
  self._eG = Pin(23, Pin.OUT)
  self.errors = 0
  self._T = 0
  self.wlan_ap = network.WLAN(network.AP_IF)
  try:
   network.WLAN(network.STA_IF).config(pm=network.WLAN.PM_NONE)
  except Exception as e:
   pass
  self._dV = 1200
  self._bn = 0
  self._bo = None
  self._dH()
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
   self._S = True
   _an = self.wifiManager.wlan_sta.ifconfig()
  except Exception as e:
   pass
 async def _ec(self):
  while True:
   await self._ap.ledHandler()
   await asyncio.sleep(0.1)
 async def _dz(self):
  while True:
   await self._aa.ledHandler()
   await asyncio.sleep(0.1)
 async def _bC(self):
  while True:
   if self.wifiManager.isConnected() and self.wattmeter._cU == False:
    try:
     _fa(b'ntp')
     ntptime.host = '129.6.15.28'
     ntptime.settime()
     rtc = RTC()
     import utime
     _ei = utime.time()
     _ai = int(self.setting.config['in,TIME-ZONE'])
     _ej = _ei + _ai * 3600
     _cj = utime.localtime(_ej)
     if len(_cj) == 8:
      year, _fr, mday, hour, _eI, second, _em, _en = _cj
      rtc.datetime((year, _fr, mday, 0, hour, _eI, second, 0))
      self.wattmeter._cU = True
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
 def _cg(self):
  try:
   return bool(self.wlan_ap.active())
  except Exception as e:
   return None
 def _dH(self):
  try:
   self.wlan_ap.active(True)
  except Exception as e:
   return
  try:
   self.wlan_ap.config(essid=self.wifiManager.ap_ssid, password=self.wifiManager.ap_password, authmode=self.wifiManager.ap_authmode)
  except Exception as e:
   self._cV()
 def _cV(self):
  try:
   self.wlan_ap.active(False)
  except Exception as e:
   pass
 def _cn(self, enabled):
  if enabled:
   self._ap.addState(1)
  else:
   self._ap.removeState(1)
  current = self._cg()
  if current == enabled:
   self._bo = enabled
   self._bn = 0
   return
  if current is None and self._bo == enabled:
   return
  if enabled:
   self._dH()
  else:
   self._cV()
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
    if self._dV > 0:
     self._dV -= 1
    _bS = self.setting._cd('sw,Wi-Fi AP', True)
    self._cn(_bS or self._dV > 0)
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
    if state in _bf:
     return True
  except Exception as e:
   pass
  return False
 async def _R(self):
  start = time.ticks_ms()
  await asyncio.sleep_ms(200)
  return time.ticks_diff(time.ticks_ms(), start) - 200 < 2000
 async def _dJ(self):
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
   _dY = 0
   while _dY < 1024:
    rest = await asyncio.wait_for(reader.read(128), 20)
    if not rest:
     break
    _dY += len(rest)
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
  if not _bi:
   return
  fails = 0
  _eK = False
  await asyncio.sleep(300)
  while True:
   _fa(b'probe')
   try:
    ok = await self._dJ()
    if ok is None:
     pass
    elif ok:
     fails = 0
     _eK = True
    elif not await self._R():
     fails = fails - 1 if fails > 0 else 0
    else:
     fails += 1
     if fails >= 8:
      fails = 8
      if not _eK:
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
   _fa(b'wifi')
   try:
    if self.wifiManager.isConnected():
     if self.setting.config['DHCP'] == '0' and (not self._S):
      self._aF()
     elif self.setting.config['DHCP'] == '1':
      self._y()
     self._ap.addState(2)
     if not self._d:
      self._d = True
    else:
     self._S = False
     self._ap.removeState(2)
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
   _fa(b'watt')
   try:
    await self.wattmeter._K()
    self._aa.removeState(2)
    self.errors &= ~2
   except Exception as e:
    self._aa.addState(2)
    self.errors |= 2
   _fa(b'evse')
   try:
    await self.evse.evse_handler()
    self._aa.removeState(1)
    self.errors &= ~1
   except Exception as e:
    self._aa.addState(1)
    self.errors |= 1
   _fa(b'gc')
   collect()
   await asyncio.sleep_ms(max(0, 1500 - self.evse._bA))
 async def _ar(self):
  tick = 0
  _dx = None
  while True:
   self.wdt.feed()
   try:
    now = time.ticks_ms()
    self._cW += time.ticks_diff(now, self._aT)
    self._aT = now
    self.setting.config['ERRORS'] = str(self.errors)
    collect()
    tick += 1
    if tick >= 60:
     tick = 0
   except Exception as e:
    msg = str(e)
    if msg != _dx:
     _dx = msg
   await asyncio.sleep(1)
 def _cH(self):
  return {'uptime_s': self._cW // 1000, 'reset_cause': self.reset_cause, 'last_step': self.last_step, 'errors': self.errors, 'wattmeter_ok': self.wattmeter._bV(), 'evse_rs485': getattr(self.evse._ao, 'stats', None)}
 async def _ac(self):
  while True:
   try:
    if self.wifiManager.isConnected():
     collect()
     _fa(b'lan')
     from main import meter_lan
     await meter_lan.respond(self.wifiManager, self.setting, self.wattmeter)
   except Exception as e:
    pass
   await asyncio.sleep(5)
 def mainTaskHandlerRun(self):
  loop = asyncio.get_event_loop()
  loop.create_task(self._bI())
  loop.create_task(self._cA())
  loop.create_task(self._ar())
  loop.create_task(self._bC())
  loop.create_task(self._H())
  loop.create_task(self._dz())
  loop.create_task(self._ec())
  loop.create_task(self.webServerApp._aI())
  loop.create_task(self._bH())
  loop.create_task(self._ac())
  if self.modbus_tcp is not None:
   loop.create_task(self.modbus_tcp.run())
  loop.run_forever()
