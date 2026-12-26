import uasyncio as asyncio
import ulogging
from umodbus.modbus import ModbusTCP
import ujson as json
from gc import collect
collect()
class _S:
 def __init__(self, wattmeter_data, setting_data, wifi, port=502, ip='0.0.0.0', debug=False):
  self.port = port
  self.wifi = wifi
  self.data = wattmeter_data
  self.ip = ip
  self.debug = debug
  self.server = None
  self.client = None
  self._ew = ulogging.getLogger(__name__)
  if debug:
   self._ew.setLevel(ulogging.DEBUG)
  else:
   self._ew.setLevel(ulogging.INFO)
  self._W()
  collect()
  with open('main/registers.json', 'r') as file:
   _u = json.load(file)
  collect()
  self.client.setup_registers(registers=_u, use_default_vals=True)
  _br = float(setting_data['txt,ACTUAL SW VERSION'])
  self._bX = '{}'.format(int(_br * 1000))
  _az = hex(int(self._bX[2:], 10)).replace('0x', '')
  self._bX = int('{}{}'.format(int(_br * 10), _az), 16)
  _cO = ('00000' + str(setting_data['ID']))[-5:]
  _ci = ['{:02x}'.format(ord('0'))]
  for i in _cO:
   _ci.append('{:02x}'.format(ord(i) & 255))
  self._aB = list()
  for i in range(0, 6, 2):
   self._aB.append('0x{}{}'.format(_ci[i], _ci[i + 1]))
 def _W(self):
  try:
   if self.client is None:
    self.client = ModbusTCP()
   if not self.client.get_bound_status():
    self.client.bind(local_ip=self.ip, local_port=self.port)
   return True
  except Exception as e:
   self._ew.error('modbus bind: {}'.format(e))
   return False
 async def run(self):
  self._v()
  while True:
   self._o()
   if self.wifi.isConnected():
    try:
     self._D()
     self.client.process()
    except Exception as e:
     self._ew.error(e)
     self._W()
   await asyncio.sleep(0.4)
 def _D(self):
  try:
   sock = self.client._itf._client_sock
   if sock is not None:
    sock.settimeout(0)
  except Exception:
   pass
 def _v(self):
  self.client.set_hreg(11, [1648])
  self.client.set_hreg(770, [4126])
  self.client.set_hreg(772, [self._bX])
  self.client.set_hreg(4098, [4])
  self.client.set_hreg(20480, [18799, 29805, 25972, 25970, int(self._aB[0], 16), int(self._aB[1], 16), int(self._aB[2], 16)])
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
  _fi = (p1 + p2 + p3) * 10
  self.client.set_hreg(40, [_fi & 65535, _fi >> 16 & 65535])
  self.client.set_hreg(51, [500])
  _bU = int((self.data['E1tP'] + self.data['E2tP'] + self.data['E3tP']) / 10)
  self.client.set_hreg(52, [_bU & 65535, _bU >> 16 & 65535])
  _bT = int((self.data['E1tN'] + self.data['E2tN'] + self.data['E3tN']) / 10)
  self.client.set_hreg(78, [_bT & 65535, _bT >> 16 & 65535])
  self.client.set_hreg(64, [int(self.data['E1tP'] / 10) & 65535, int(self.data['E1tP'] / 10) >> 16 & 65535])
  self.client.set_hreg(66, [int(self.data['E2tP'] / 10) & 65535, int(self.data['E2tP'] / 10) >> 16 & 65535])
  self.client.set_hreg(68, [int(self.data['E3tP'] / 10) & 65535, int(self.data['E3tP'] / 10) >> 16 & 65535])
