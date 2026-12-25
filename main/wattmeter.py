import ujson as json
import time
from machine import Pin, UART
from gc import collect
import ulogging
collect()
_bF = {1000: 'I1 I2 I3 U1 U2 U3 P1 P2 P3 S1 S2 S3', 1015: 'F1 F2 F3', 3102: 'E1dP E2dP E3dP E1dN E2dN E3dN W1 W2 W3 R1 R2 R3'}
_dy = 'E1tP E2tP E3tP E1tN E2tN E3tN'
def _eO(raw, i):
 return raw[2 * i] << 8 | raw[2 * i + 1]
def _phases(raw, i):
 return _eO(raw, i) + _eO(raw, i + 1) + _eO(raw, i + 2)
class Wattmeter:
 def __init__(self, wattmeter, setting):
  self.relay = Pin(25, Pin.OUT)
  self.wattmeter_interface = wattmeter
  self._bM = _cg()
  self._aS = _bb()
  self.daily_consumption = 'daily_consumption.dat'
  self._cI = False
  self._by = False
  self._bs = 0
  self._cA = -1
  self._di = 0
  self._bZ = 0
  self._cB = 0
  self.test = 0
  self._aC = 0
  self.setting = setting
  self._B = 0
  self._bO = False
  self._az = []
  self._ct = 3
  self._bM.data['ID'] = self.setting.config['ID']
  self._ej = ulogging.getLogger('Wattmeter')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._ej.setLevel(ulogging.DEBUG)
  else:
   self._ej.setLevel(ulogging.INFO)
 async def _I(self):
  if self._by is False and self._cI:
   self._aC = time.time()
   self._bs = int(time.localtime()[4])
   self._di = int(time.localtime()[2])
   self._bZ = int(time.localtime()[1])
   self._cB = int(time.localtime()[0])
   self._bM.data['D'] = self._aS.read_data(self.daily_consumption)
   self._bM.data['M'] = self._aS._C(self.daily_consumption)
   self._by = True
  self._bM.data['BREAKER'] = self.setting.config['in,MAX-CURRENT-FROM-GRID-A']
  self._bM.data['RUN_TIME'] = int(time.time() - self._aC)
  _aR = str(time.localtime()[0])[-2:]
  self._bM.data['WATTMETER_TIME'] = '{0:02}.{1:02}.{2}  {3:02}:{4:02}:{5:02}'.format(time.localtime()[2], time.localtime()[1], _aR, time.localtime()[3], time.localtime()[4], time.localtime()[5])
  _bn = await self._k(1000, 12) == 'SUCCESS_READ'
  if _bn:
   self._ct = 0
  elif self._ct < 3:
   self._ct += 1
  await self._k(2502, 6)
  await self._k(2802, 6)
  await self._k(3102, 12)
  await self._k(2902, 6)
  await self._k(1015, 3)
  await self._k(4000, 12)
  await self._k(200, 1)
  if self.setting.config['sw,P-E15-GUARD'] == '1':
   self._N()
  else:
   self._aw()
  if self._bs != int(time.localtime()[4]):
   if len(self._bM.data['Pm']) < 61:
    self._bM.data['Pm'].append(self._bM.data['Em'] * 6)
   else:
    self._bM.data['Pm'] = self._bM.data['Pm'][1:]
    self._bM.data['Pm'].append(self._bM.data['Em'] * 6)
   self._bM.data['Pm'][0] = len(self._bM.data['Pm'])
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(100, [1])
   self._bs = int(time.localtime()[4])
   if self._bs % 15 == 0:
    self._bO = False
    self._az.clear()
   self._az.append(int(self._bM.data['Em'] / 10))
  if self._cI:
   if self._cA != int(time.localtime()[3]):
    status = await self._k(100, 1)
    async with self.wattmeter_interface as w:
     await w.writeWattmeterRegister(101, [1])
    self._cA = int(time.localtime()[3])
    values = self._bM.data
    records = values['Es']
    if len(records) >= 97:
     records = records[4:]
    records += (self._cA, values['Eh'], values['En'], values['A'])
    records[0] = len(records)
    values['Es'] = records
   else:
    values = self._bM.data
    records = values['Es']
    n = min(len(records), 97)
    records[n - 3] = values['Eh']
    records[n - 2] = values['En']
    records[n - 1] = values['A']
  if self._di != int(time.localtime()[2]) and self._cI and self._by:
   status = await self._k(100, 1)
   day = {'{0:02}/{1:02}/{2}'.format(self._bZ, self._di, str(self._cB)[-2:]): [self._bM.data['E1dP'] + self._bM.data['E2dP'] + self._bM.data['E3dP'], self._bM.data['E1dN'] + self._bM.data['E2dN'] + self._bM.data['E3dN']]}
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(102, [1])
   self._cB = int(time.localtime()[0])
   self._bZ = int(time.localtime()[1])
   self._di = int(time.localtime()[2])
   self._aS.write_data(self.daily_consumption, day)
   self._bM.data['D'] = self._aS.read_data(self.daily_consumption, 31)
   self._bM.data['M'] = self._aS._C(self.daily_consumption)
  if not _bn:
   raise Exception('no data from wattmeter ({}x)'.format(self._ct))
 def _bN(self):
  return self._ct < 3
 async def _k(self, reg, length):
  try:
   async with self.wattmeter_interface as w:
    receive_data = await w.readWattmeterRegister(reg, length)
   if receive_data is None or receive_data == 'Null':
    return 'NO_DATA'
   data = self._bM.data
   keys = _bF.get(reg)
   if keys is not None:
    for i, key in enumerate(keys.split()):
     data[key] = _eO(receive_data, i)
   elif reg == 200:
    data['A'] = 1 if str(_eO(receive_data, 0)) == self.setting.config['sw,AC IN ACTIVE: HIGH'] else 0
   elif reg == 2502:
    data['Em'] = _phases(receive_data, 0) - _phases(receive_data, 3)
   elif reg == 2802:
    data['Eh'] = _phases(receive_data, 0)
    data['En'] = _phases(receive_data, 3)
   elif reg == 2902:
    data['EpDP'] = _phases(receive_data, 0)
    data['EpDN'] = _phases(receive_data, 3)
   elif reg == 4000:
    for i, key in enumerate(_dy.split()):
     data[key] = _eO(receive_data, 2 * i + 1) << 16 | _eO(receive_data, 2 * i)
   else:
    return 'Timed out waiting for result.'
   return 'SUCCESS_READ'
  except Exception as e:
   return 'Exception: {}. UART is probably not connected.'.format(e)
 def _N(self):
  if self._bO is False:
   _eP = int(self.setting.config['in,MAX-P-KW']) * 1000
   _dL = int(int(self.setting.config['in,MAX-E15-KWH']) * 100)
   p1 = self._bM.data['P1'] - 65536 if self._bM.data['P1'] > 32767 else self._bM.data['P1']
   p2 = self._bM.data['P2'] - 65536 if self._bM.data['P2'] > 32767 else self._bM.data['P2']
   p3 = self._bM.data['P3'] - 65536 if self._bM.data['P3'] > 32767 else self._bM.data['P3']
   _eV = sum([p1, p2, p3])
   e15 = self._az
   _aY = 0
   for _az in e15:
    _aY += _az
   if _aY < -_dL or _eV < -_eP:
    self.relay.off()
    self._bM.data['RELAY'] = 0
    self._bO = True
   else:
    self.relay.on()
    self._bM.data['RELAY'] = 1
  else:
   self._B += 1
   self.relay.off()
   if self._B > 40:
    self._bO = False
    self._B = 0
 def _G(self):
  if self.relay.value():
   self.relay.off()
   self._bM.data['RELAY'] = 0
   return False
  else:
   self.relay.on()
   self._bM.data['RELAY'] = 1
   return True
 def _aw(self):
  if self.setting.config['sw,WHEN OVERFLOW: RELAY ON'] == '1':
   i1_n = 0
   i2_n = 0
   i3_n = 0
   if self._bM.data['I1'] > 32767:
    i1_n = (self._bM.data['I1'] - 65536) / 100
   if self._bM.data['I2'] > 32767:
    i2_n = (self._bM.data['I2'] - 65536) / 100
   if self._bM.data['I3'] > 32767:
    i3_n = (self._bM.data['I3'] - 65536) / 100
   if i1_n < 0 or i2_n < 0 or i3_n < 0:
    self.relay.on()
   else:
    self.relay.off()
  elif self.setting.config['sw,WHEN AC IN: RELAY ON'] == '1':
   if self._bM.data['A'] == 1:
    self.relay.on()
   else:
    self.relay.off()
  if self.relay.value():
   self._bM.data['RELAY'] = 1
  else:
   self._bM.data['RELAY'] = 0
class _cg:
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
class _bb:
 def read_data(self, file, length=None):
  data = []
  try:
   _dF = self._bL(file)
   _cF = 0
   data = []
   for row in _dF:
    collect()
    _cF += 1
   _dF = self._bL(file)
   cnt = 0
   for i in _dF:
    cnt += 1
    if cnt > _cF - 31:
     data.append(i.replace('\n', ''))
    collect()
   return data
  except Exception as e:
   return []
 def _bL(self, _cy):
  for row in open(_cy, 'r'):
   try:
    yield row
   except StopIteration:
    return
 def _C(self, file):
  _eh = []
  _bZ = 0
  _cB = 0
  _ab = 0
  _Z = 0
  try:
   _dF = self._bL(file)
   for line in _dF:
    line = line.replace('\n', '').replace('/', ':').replace('[', '').replace(']', '').replace(',', ':').replace(' ', '').split(':')
    if _bZ == 0:
     _bZ = int(line[0])
     _cB = int(line[2])
    if _bZ != int(line[0]):
     if len(_eh) < 36:
      _eh.append('{}/{}:[{},{}]'.format(_bZ, _cB, _ab, _Z))
     else:
      _eh = _eh[1:]
      _eh.append('{}/{}:[{},{}]'.format(_bZ, _cB, _ab, _Z))
     _ab = 0
     _Z = 0
     _bZ = int(line[0])
     _cB = int(line[2])
    _ab += int(line[3])
    _Z += int(line[4])
    collect()
   if len(_eh) < 36:
    _eh.append('{}/{}:[{},{}]'.format(_bZ, _cB, _ab, _Z))
   else:
    _eh = _eh[1:]
    _eh.append('{}/{}:[{},{}]'.format(_bZ, _cB, _ab, _Z))
   return _eh
  except Exception as e:
   return []
 def write_data(self, file, data):
  lines = []
  for variable, value in data.items():
   lines.append(('%s:%s\n' % (variable, value)).replace(' ', ''))
  with open(file, 'a+') as f:
   f.write(''.join(lines))
