import uasyncio as asyncio
import ulogging
from umodbus.modbus import ModbusTCP
import ujson as json
from gc import collect
collect()
class _R:
 def __init__(self, wattmeter_data, setting_data, wifi, port=502, ip='0.0.0.0', debug=False):
  self.port = port
  self.wifi = wifi
  self.data = wattmeter_data
  self.ip = ip
  self.debug = debug
  self.server = None
  self.client = None
  self._eU = ulogging.getLogger(__name__)
  if debug:
   self._eU.setLevel(ulogging.DEBUG)
  else:
   self._eU.setLevel(ulogging.INFO)
  self._X()
  collect()
  with open('main/registers.json', 'r') as file:
   _s = json.load(file)
  collect()
  self.client.setup_registers(registers=_s, use_default_vals=True)
  _bv = float(setting_data['txt,ACTUAL SW VERSION'])
  self._cc = '{}'.format(int(_bv * 1000))
  _aB = hex(int(self._cc[2:], 10)).replace('0x', '')
  self._cc = int('{}{}'.format(int(_bv * 10), _aB), 16)
  _cT = ('00000' + str(setting_data['ID']))[-5:]
  _cn = ['{:02x}'.format(ord('0'))]
  for i in _cT:
   _cn.append('{:02x}'.format(ord(i) & 255))
  self._aD = list()
  for i in range(0, 6, 2):
   self._aD.append('0x{}{}'.format(_cn[i], _cn[i + 1]))
 def _X(self):
  try:
   if self.client is None:
    self.client = ModbusTCP()
   if not self.client.get_bound_status():
    self.client.bind(local_ip=self.ip, local_port=self.port)
   return True
  except Exception as e:
   self._eU.error('modbus bind: {}'.format(e))
   return False
 async def run(self):
  self._t()
  while True:
   self._j()
   if self.wifi.isConnected():
    try:
     self._C()
     self.client.process()
    except Exception as e:
     self._eU.error(e)
     self._X()
   await asyncio.sleep(0.4)
 def _C(self):
  try:
   sock = self.client._itf._client_sock
   if sock is not None:
    sock.settimeout(0)
  except Exception:
   pass
 def _t(self):
  self.client.set_hreg(11, [1648])
  self.client.set_hreg(770, [4126])
  self.client.set_hreg(772, [self._cc])
  self.client.set_hreg(4098, [4])
  self.client.set_hreg(20480, [18799, 29805, 25972, 25970, int(self._aD[0], 16), int(self._aD[1], 16), int(self._aD[2], 16)])
  self.client.set_hreg(40960, [7])
  self.client.set_hreg(41216, [1])
 def _j(self):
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
  _fK = (p1 + p2 + p3) * 10
  self.client.set_hreg(40, [_fK & 65535, _fK >> 16 & 65535])
  self.client.set_hreg(51, [500])
  _bZ = int((self.data['E1tP'] + self.data['E2tP'] + self.data['E3tP']) / 10)
  self.client.set_hreg(52, [_bZ & 65535, _bZ >> 16 & 65535])
  _bY = int((self.data['E1tN'] + self.data['E2tN'] + self.data['E3tN']) / 10)
  self.client.set_hreg(78, [_bY & 65535, _bY >> 16 & 65535])
  self.client.set_hreg(64, [int(self.data['E1tP'] / 10) & 65535, int(self.data['E1tP'] / 10) >> 16 & 65535])
  self.client.set_hreg(66, [int(self.data['E2tP'] / 10) & 65535, int(self.data['E2tP'] / 10) >> 16 & 65535])
  self.client.set_hreg(68, [int(self.data['E3tP'] / 10) & 65535, int(self.data['E3tP'] / 10) >> 16 & 65535])
