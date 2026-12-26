import ujson as json
import time
from machine import Pin, UART
from gc import collect
import ulogging
collect()
_bK = {1000: 'I1 I2 I3 U1 U2 U3 P1 P2 P3 S1 S2 S3', 1015: 'F1 F2 F3', 3102: 'E1dP E2dP E3dP E1dN E2dN E3dN W1 W2 W3 R1 R2 R3'}
_dR = 'E1tP E2tP E3tP E1tN E2tN E3tN'
def _fE(raw, i):
 return raw[2 * i] << 8 | raw[2 * i + 1]
def _phases(raw, i):
 return _fE(raw, i) + _fE(raw, i + 1) + _fE(raw, i + 2)
class Wattmeter:
 def __init__(self, wattmeter, setting):
  self.relay = Pin(25, Pin.OUT)
  self.wattmeter_interface = wattmeter
  self._bU = _cp()
  self._aW = _bf()
  self.daily_consumption = 'daily_consumption.dat'
  self._cT = False
  self._bD = False
  self._by = 0
  self._cL = -1
  self._dx = 0
  self._ci = 0
  self._cM = 0
  self.test = 0
  self._aE = 0
  self.setting = setting
  self._A = 0
  self._bW = False
  self._aB = []
  self._cD = 3
  self._bU.data['ID'] = self.setting.config['ID']
  self._eT = ulogging.getLogger('Wattmeter')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eT.setLevel(ulogging.DEBUG)
  else:
   self._eT.setLevel(ulogging.INFO)
 async def _H(self):
  if self._bD is False and self._cT:
   self._aE = time.time()
   self._by = int(time.localtime()[4])
   self._dx = int(time.localtime()[2])
   self._ci = int(time.localtime()[1])
   self._cM = int(time.localtime()[0])
   self._bU.data['D'] = self._aW.read_data(self.daily_consumption)
   self._bU.data['M'] = self._aW._B(self.daily_consumption)
   self._bD = True
  self._bU.data['BREAKER'] = self.setting.config['in,MAX-CURRENT-FROM-GRID-A']
  self._bU.data['RUN_TIME'] = int(time.time() - self._aE)
  _aV = str(time.localtime()[0])[-2:]
  self._bU.data['WATTMETER_TIME'] = '{0:02}.{1:02}.{2}  {3:02}:{4:02}:{5:02}'.format(time.localtime()[2], time.localtime()[1], _aV, time.localtime()[3], time.localtime()[4], time.localtime()[5])
  _bs = await self._i(1000, 12) == 'SUCCESS_READ'
  if _bs:
   self._cD = 0
  elif self._cD < 3:
   self._cD += 1
  await self._i(2502, 6)
  await self._i(2802, 6)
  await self._i(3102, 12)
  await self._i(2902, 6)
  await self._i(1015, 3)
  await self._i(4000, 12)
  await self._i(200, 1)
  if self.setting.config['sw,P-E15-GUARD'] == '1':
   self._M()
  else:
   self._ay()
  if self._by != int(time.localtime()[4]):
   records = self._bU.data['Pm']
   if len(records) >= 61:
    records.pop(0)
   records.append(self._bU.data['Em'] * 6)
   records[0] = len(records)
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(100, [1])
   self._by = int(time.localtime()[4])
   if self._by % 15 == 0:
    self._bW = False
    self._aB.clear()
   self._aB.append(int(self._bU.data['Em'] / 10))
  if self._cT:
   if self._cL != int(time.localtime()[3]):
    status = await self._i(100, 1)
    async with self.wattmeter_interface as w:
     await w.writeWattmeterRegister(101, [1])
    self._cL = int(time.localtime()[3])
    values = self._bU.data
    records = values['Es']
    if len(records) >= 97:
     for _ in range(4):
      records.pop(0)
    records += (self._cL, values['Eh'], values['En'], values['A'])
    records[0] = len(records)
   else:
    values = self._bU.data
    records = values['Es']
    n = min(len(records), 97)
    records[n - 3] = values['Eh']
    records[n - 2] = values['En']
    records[n - 1] = values['A']
  if self._dx != int(time.localtime()[2]) and self._cT and self._bD:
   status = await self._i(100, 1)
   day = {'{0:02}/{1:02}/{2}'.format(self._ci, self._dx, str(self._cM)[-2:]): [self._bU.data['E1dP'] + self._bU.data['E2dP'] + self._bU.data['E3dP'], self._bU.data['E1dN'] + self._bU.data['E2dN'] + self._bU.data['E3dN']]}
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(102, [1])
   self._cM = int(time.localtime()[0])
   self._ci = int(time.localtime()[1])
   self._dx = int(time.localtime()[2])
   self._aW.write_data(self.daily_consumption, day)
   self._bU.data['D'] = self._aW.read_data(self.daily_consumption, 31)
   self._bU.data['M'] = self._aW._B(self.daily_consumption)
  if not _bs:
   raise Exception('no data from wattmeter ({}x)'.format(self._cD))
 def _bV(self):
  return self._cD < 3
 async def _i(self, reg, length):
  try:
   async with self.wattmeter_interface as w:
    receive_data = await w.readWattmeterRegister(reg, length)
   if receive_data is None or receive_data == 'Null':
    return 'NO_DATA'
   data = self._bU.data
   keys = _bK.get(reg)
   if keys is not None:
    for i, key in enumerate(keys.split()):
     data[key] = _fE(receive_data, i)
   elif reg == 200:
    data['A'] = 1 if str(_fE(receive_data, 0)) == self.setting.config['sw,AC IN ACTIVE: HIGH'] else 0
   elif reg == 2502:
    data['Em'] = _phases(receive_data, 0) - _phases(receive_data, 3)
   elif reg == 2802:
    data['Eh'] = _phases(receive_data, 0)
    data['En'] = _phases(receive_data, 3)
   elif reg == 2902:
    data['EpDP'] = _phases(receive_data, 0)
    data['EpDN'] = _phases(receive_data, 3)
   elif reg == 4000:
    for i, key in enumerate(_dR.split()):
     data[key] = _fE(receive_data, 2 * i + 1) << 16 | _fE(receive_data, 2 * i)
   else:
    return 'Timed out waiting for result.'
   return 'SUCCESS_READ'
  except Exception as e:
   return 'Exception: {}. UART is probably not connected.'.format(e)
 def _M(self):
  if self._bW is False:
   _fF = int(self.setting.config['in,MAX-P-KW']) * 1000
   _em = int(int(self.setting.config['in,MAX-E15-KWH']) * 100)
   p1 = self._bU.data['P1'] - 65536 if self._bU.data['P1'] > 32767 else self._bU.data['P1']
   p2 = self._bU.data['P2'] - 65536 if self._bU.data['P2'] > 32767 else self._bU.data['P2']
   p3 = self._bU.data['P3'] - 65536 if self._bU.data['P3'] > 32767 else self._bU.data['P3']
   _fM = sum([p1, p2, p3])
   e15 = self._aB
   _bc = 0
   for _aB in e15:
    _bc += _aB
   if _bc < -_em or _fM < -_fF:
    self.relay.off()
    self._bU.data['RELAY'] = 0
    self._bW = True
   else:
    self.relay.on()
    self._bU.data['RELAY'] = 1
  else:
   self._A += 1
   self.relay.off()
   if self._A > 40:
    self._bW = False
    self._A = 0
 def _G(self):
  if self.relay.value():
   self.relay.off()
   self._bU.data['RELAY'] = 0
   return False
  else:
   self.relay.on()
   self._bU.data['RELAY'] = 1
   return True
 def _ay(self):
  if self.setting.config['sw,WHEN OVERFLOW: RELAY ON'] == '1':
   i1_n = 0
   i2_n = 0
   i3_n = 0
   if self._bU.data['I1'] > 32767:
    i1_n = (self._bU.data['I1'] - 65536) / 100
   if self._bU.data['I2'] > 32767:
    i2_n = (self._bU.data['I2'] - 65536) / 100
   if self._bU.data['I3'] > 32767:
    i3_n = (self._bU.data['I3'] - 65536) / 100
   if i1_n < 0 or i2_n < 0 or i3_n < 0:
    self.relay.on()
   else:
    self.relay.off()
  elif self.setting.config['sw,WHEN AC IN: RELAY ON'] == '1':
   if self._bU.data['A'] == 1:
    self.relay.on()
   else:
    self.relay.off()
  if self.relay.value():
   self._bU.data['RELAY'] = 1
  else:
   self._bU.data['RELAY'] = 0
class _cp:
 def __str__(self):
  return json.dumps(self.data)
 def __init__(self):
  self.data = {}
  for key in 'I1 I2 I3 U1 U2 U3 F1 F2 F3 W1 W2 W3 R1 R2 R3 Em Eh En P1 P2 P3 S1 S2 S3 A Pm Es D M E1dP E2dP E3dP E1dN E2dN E3dN EpDP EpDN E1tP E2tP E3tP E1tN E2tN E3tN RUN_TIME WATTMETER_TIME ID BREAKER chargeMode'.split():
   self.data[key] = 0
  self.data['Pm'] = [0]
  self.data['Es'] = [0]
  self.data['D'] = []
  self.data['M'] = []
class _bf:
 def read_data(self, file, length=None):
  data = []
  try:
   _eg = self._bT(file)
   _cQ = 0
   data = []
   for row in _eg:
    collect()
    _cQ += 1
   _eg = self._bT(file)
   cnt = 0
   for i in _eg:
    cnt += 1
    if cnt > _cQ - 31:
     data.append(i.replace('\n', ''))
    collect()
   return data
  except Exception as e:
   return []
 def _bT(self, _cI):
  for row in open(_cI, 'r'):
   try:
    yield row
   except StopIteration:
    return
 def _B(self, file):
  _eQ = []
  _ci = 0
  _cM = 0
  _ac = 0
  _aa = 0
  try:
   _eg = self._bT(file)
   for line in _eg:
    line = line.replace('\n', '').replace('/', ':').replace('[', '').replace(']', '').replace(',', ':').replace(' ', '').split(':')
    if _ci == 0:
     _ci = int(line[0])
     _cM = int(line[2])
    if _ci != int(line[0]):
     if len(_eQ) < 36:
      _eQ.append('{}/{}:[{},{}]'.format(_ci, _cM, _ac, _aa))
     else:
      _eQ = _eQ[1:]
      _eQ.append('{}/{}:[{},{}]'.format(_ci, _cM, _ac, _aa))
     _ac = 0
     _aa = 0
     _ci = int(line[0])
     _cM = int(line[2])
    _ac += int(line[3])
    _aa += int(line[4])
    collect()
   if len(_eQ) < 36:
    _eQ.append('{}/{}:[{},{}]'.format(_ci, _cM, _ac, _aa))
   else:
    _eQ = _eQ[1:]
    _eQ.append('{}/{}:[{},{}]'.format(_ci, _cM, _ac, _aa))
   return _eQ
  except Exception as e:
   return []
 def write_data(self, file, data):
  lines = []
  for variable, value in data.items():
   lines.append(('%s:%s\n' % (variable, value)).replace(' ', ''))
  with open(file, 'a+') as f:
   f.write(''.join(lines))
