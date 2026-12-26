import uasyncio as asyncio
import ulogging
from umodbus.modbus import ModbusTCP
import ujson as json
from gc import collect
collect()
class _U:
 def __init__(self, wattmeter_data, setting_data, wifi, port=502, ip='0.0.0.0', debug=False):
  self.port = port
  self.wifi = wifi
  self.data = wattmeter_data
  self.ip = ip
  self.debug = debug
  self.server = None
  self.client = None
  self._eH = ulogging.getLogger(__name__)
  if debug:
   self._eH.setLevel(ulogging.DEBUG)
  else:
   self._eH.setLevel(ulogging.INFO)
  self._Z()
  collect()
  with open('main/registers.json', 'r') as file:
   _u = json.load(file)
  collect()
  self.client.setup_registers(registers=_u, use_default_vals=True)
  _bu = float(setting_data['txt,ACTUAL SW VERSION'])
  self._cb = '{}'.format(int(_bu * 1000))
  _aC = hex(int(self._cb[2:], 10)).replace('0x', '')
  self._cb = int('{}{}'.format(int(_bu * 10), _aC), 16)
  _cT = ('00000' + str(setting_data['ID']))[-5:]
  _cm = ['{:02x}'.format(ord('0'))]
  for i in _cT:
   _cm.append('{:02x}'.format(ord(i) & 255))
  self._aE = list()
  for i in range(0, 6, 2):
   self._aE.append('0x{}{}'.format(_cm[i], _cm[i + 1]))
 def _Z(self):
  try:
   if self.client is None:
    self.client = ModbusTCP()
   if not self.client.get_bound_status():
    self.client.bind(local_ip=self.ip, local_port=self.port)
   return True
  except Exception as e:
   self._eH.error('modbus bind: {}'.format(e))
   return False
 async def run(self):
  self._v()
  while True:
   self._o()
   if self.wifi.isConnected():
    try:
     self._E()
     self.client.process()
    except Exception as e:
     self._eH.error(e)
     self._Z()
   await asyncio.sleep(0.4)
 def _E(self):
  try:
   sock = self.client._itf._client_sock
   if sock is not None:
    sock.settimeout(0)
  except Exception:
   pass
 def _v(self):
  self.client.set_hreg(11, [1648])
  self.client.set_hreg(770, [4126])
  self.client.set_hreg(772, [self._cb])
  self.client.set_hreg(4098, [4])
  self.client.set_hreg(20480, [18799, 29805, 25972, 25970, int(self._aE[0], 16), int(self._aE[1], 16), int(self._aE[2], 16)])
  self.client.set_hreg(40960, [7])
  self.client.set_hreg(41216, [1])
 def _o(self):
  self.client.set_hreg(0, [self.data['U2'] * 10, 0])
  self.client.set_hreg(2, [self.data['U2'] * 10, 0])
  self.client.set_hreg(4, [self.data['U3'] * 10, 0])
  i1 = self.data['I1'] if self.data['I1'] < 32768 else self.data['I1'] - 65536
  self.client.set_hreg(12, [i1 * 10 & 65535, i1 * 10 >> 16 & 65535])
  i2 = self.data['I2'] if self.data['I2'] < 32768 else self.data['I2'] - 65536
  self.client.set_hreg(14, [i2 * 10 & 65535, i2 * 10 >> 16 & 65535])
  i3 = self.data['I3'] if self.data['I3'] < 32768 else self.data['I3'] - 65536
  self.client.set_hreg(16, [i3 * 10 & 65535, i3 * 10 >> 16 & 65535])
  p1 = self.data['P1'] if self.data['P1'] < 32768 else self.data['P1'] - 65536
  self.client.set_hreg(18, [p1 * 10 & 65535, p1 * 10 >> 16 & 65535])
  p2 = self.data['P2'] if self.data['P2'] < 32768 else self.data['P2'] - 65536
  self.client.set_hreg(20, [p2 * 10 & 65535, p2 * 10 >> 16 & 65535])
  p3 = self.data['P3'] if self.data['P3'] < 32768 else self.data['P3'] - 65536
  self.client.set_hreg(22, [p3 * 10 & 65535, p3 * 10 >> 16 & 65535])
  _fu = (p1 + p2 + p3) * 10
  self.client.set_hreg(40, [_fu & 65535, _fu >> 16 & 65535])
  self.client.set_hreg(51, [500])
  _bY = int((self.data['E1tP'] + self.data['E2tP'] + self.data['E3tP']) / 10)
  self.client.set_hreg(52, [_bY & 65535, _bY >> 16 & 65535])
  _bX = int((self.data['E1tN'] + self.data['E2tN'] + self.data['E3tN']) / 10)
  self.client.set_hreg(78, [_bX & 65535, _bX >> 16 & 65535])
  self.client.set_hreg(64, [int(self.data['E1tP'] / 10) & 65535, int(self.data['E1tP'] / 10) >> 16 & 65535])
  self.client.set_hreg(66, [int(self.data['E2tP'] / 10) & 65535, int(self.data['E2tP'] / 10) >> 16 & 65535])
  self.client.set_hreg(68, [int(self.data['E3tP'] / 10) & 65535, int(self.data['E3tP'] / 10) >> 16 & 65535])
