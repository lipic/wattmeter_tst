import ujson as json
import time
from machine import Pin, UART
from gc import collect
import ulogging
collect()
_bF = {1000: 'I1 I2 I3 U1 U2 U3 P1 P2 P3 S1 S2 S3', 1015: 'F1 F2 F3', 3102: 'E1dP E2dP E3dP E1dN E2dN E3dN W1 W2 W3 R1 R2 R3'}
_dD = 'E1tP E2tP E3tP E1tN E2tN E3tN'
def _eZ(raw, i):
 return raw[2 * i] << 8 | raw[2 * i + 1]
def _phases(raw, i):
 return _eZ(raw, i) + _eZ(raw, i + 1) + _eZ(raw, i + 2)
class Wattmeter:
 def __init__(self, wattmeter, setting):
  self.relay = Pin(25, Pin.OUT)
  self.wattmeter_interface = wattmeter
  self._bO = _cj()
  self._aS = _bb()
  self.daily_consumption = 'daily_consumption.dat'
  self._cN = False
  self._by = False
  self._bs = 0
  self._cE = -1
  self._dn = 0
  self._cc = 0
  self._cF = 0
  self.test = 0
  self._aC = 0
  self.setting = setting
  self._B = 0
  self._bQ = False
  self._az = []
  self._cw = 3
  self._bO.data['ID'] = self.setting.config['ID']
  self._er = ulogging.getLogger('Wattmeter')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._er.setLevel(ulogging.DEBUG)
  else:
   self._er.setLevel(ulogging.INFO)
 async def _I(self):
  if self._by is False and self._cN:
   self._aC = time.time()
   self._bs = int(time.localtime()[4])
   self._dn = int(time.localtime()[2])
   self._cc = int(time.localtime()[1])
   self._cF = int(time.localtime()[0])
   self._bO.data['D'] = self._aS.read_data(self.daily_consumption)
   self._bO.data['M'] = self._aS._C(self.daily_consumption)
   self._by = True
  self._bO.data['BREAKER'] = self.setting.config['in,MAX-CURRENT-FROM-GRID-A']
  self._bO.data['RUN_TIME'] = int(time.time() - self._aC)
  _aR = str(time.localtime()[0])[-2:]
  self._bO.data['WATTMETER_TIME'] = '{0:02}.{1:02}.{2}  {3:02}:{4:02}:{5:02}'.format(time.localtime()[2], time.localtime()[1], _aR, time.localtime()[3], time.localtime()[4], time.localtime()[5])
  _bn = await self._k(1000, 12) == 'SUCCESS_READ'
  if _bn:
   self._cw = 0
  elif self._cw < 3:
   self._cw += 1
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
   if len(self._bO.data['Pm']) < 61:
    self._bO.data['Pm'].append(self._bO.data['Em'] * 6)
   else:
    self._bO.data['Pm'] = self._bO.data['Pm'][1:]
    self._bO.data['Pm'].append(self._bO.data['Em'] * 6)
   self._bO.data['Pm'][0] = len(self._bO.data['Pm'])
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(100, [1])
   self._bs = int(time.localtime()[4])
   if self._bs % 15 == 0:
    self._bQ = False
    self._az.clear()
   self._az.append(int(self._bO.data['Em'] / 10))
  if self._cN:
   if self._cE != int(time.localtime()[3]):
    status = await self._k(100, 1)
    async with self.wattmeter_interface as w:
     await w.writeWattmeterRegister(101, [1])
    self._cE = int(time.localtime()[3])
    values = self._bO.data
    records = values['Es']
    if len(records) >= 97:
     records = records[4:]
    records += (self._cE, values['Eh'], values['En'], values['A'])
    records[0] = len(records)
    values['Es'] = records
   else:
    values = self._bO.data
    records = values['Es']
    n = min(len(records), 97)
    records[n - 3] = values['Eh']
    records[n - 2] = values['En']
    records[n - 1] = values['A']
  if self._dn != int(time.localtime()[2]) and self._cN and self._by:
   status = await self._k(100, 1)
   day = {'{0:02}/{1:02}/{2}'.format(self._cc, self._dn, str(self._cF)[-2:]): [self._bO.data['E1dP'] + self._bO.data['E2dP'] + self._bO.data['E3dP'], self._bO.data['E1dN'] + self._bO.data['E2dN'] + self._bO.data['E3dN']]}
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(102, [1])
   self._cF = int(time.localtime()[0])
   self._cc = int(time.localtime()[1])
   self._dn = int(time.localtime()[2])
   self._aS.write_data(self.daily_consumption, day)
   self._bO.data['D'] = self._aS.read_data(self.daily_consumption, 31)
   self._bO.data['M'] = self._aS._C(self.daily_consumption)
  if not _bn:
   raise Exception('no data from wattmeter ({}x)'.format(self._cw))
 def _bP(self):
  return self._cw < 3
 async def _k(self, reg, length):
  try:
   async with self.wattmeter_interface as w:
    receive_data = await w.readWattmeterRegister(reg, length)
   if receive_data is None or receive_data == 'Null':
    return 'NO_DATA'
   data = self._bO.data
   keys = _bF.get(reg)
   if keys is not None:
    for i, key in enumerate(keys.split()):
     data[key] = _eZ(receive_data, i)
   elif reg == 200:
    data['A'] = 1 if str(_eZ(receive_data, 0)) == self.setting.config['sw,AC IN ACTIVE: HIGH'] else 0
   elif reg == 2502:
    data['Em'] = _phases(receive_data, 0) - _phases(receive_data, 3)
   elif reg == 2802:
    data['Eh'] = _phases(receive_data, 0)
    data['En'] = _phases(receive_data, 3)
   elif reg == 2902:
    data['EpDP'] = _phases(receive_data, 0)
    data['EpDN'] = _phases(receive_data, 3)
   elif reg == 4000:
    for i, key in enumerate(_dD.split()):
     data[key] = _eZ(receive_data, 2 * i + 1) << 16 | _eZ(receive_data, 2 * i)
   else:
    return 'Timed out waiting for result.'
   return 'SUCCESS_READ'
  except Exception as e:
   return 'Exception: {}. UART is probably not connected.'.format(e)
 def _N(self):
  if self._bQ is False:
   _fa = int(self.setting.config['in,MAX-P-KW']) * 1000
   _dS = int(int(self.setting.config['in,MAX-E15-KWH']) * 100)
   p1 = self._bO.data['P1'] - 65536 if self._bO.data['P1'] > 32767 else self._bO.data['P1']
   p2 = self._bO.data['P2'] - 65536 if self._bO.data['P2'] > 32767 else self._bO.data['P2']
   p3 = self._bO.data['P3'] - 65536 if self._bO.data['P3'] > 32767 else self._bO.data['P3']
   _fg = sum([p1, p2, p3])
   e15 = self._az
   _aY = 0
   for _az in e15:
    _aY += _az
   if _aY < -_dS or _fg < -_fa:
    self.relay.off()
    self._bO.data['RELAY'] = 0
    self._bQ = True
   else:
    self.relay.on()
    self._bO.data['RELAY'] = 1
  else:
   self._B += 1
   self.relay.off()
   if self._B > 40:
    self._bQ = False
    self._B = 0
 def _G(self):
  if self.relay.value():
   self.relay.off()
   self._bO.data['RELAY'] = 0
   return False
  else:
   self.relay.on()
   self._bO.data['RELAY'] = 1
   return True
 def _aw(self):
  if self.setting.config['sw,WHEN OVERFLOW: RELAY ON'] == '1':
   i1_n = 0
   i2_n = 0
   i3_n = 0
   if self._bO.data['I1'] > 32767:
    i1_n = (self._bO.data['I1'] - 65536) / 100
   if self._bO.data['I2'] > 32767:
    i2_n = (self._bO.data['I2'] - 65536) / 100
   if self._bO.data['I3'] > 32767:
    i3_n = (self._bO.data['I3'] - 65536) / 100
   if i1_n < 0 or i2_n < 0 or i3_n < 0:
    self.relay.on()
   else:
    self.relay.off()
  elif self.setting.config['sw,WHEN AC IN: RELAY ON'] == '1':
   if self._bO.data['A'] == 1:
    self.relay.on()
   else:
    self.relay.off()
  if self.relay.value():
   self._bO.data['RELAY'] = 1
  else:
   self._bO.data['RELAY'] = 0
class _cj:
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
   _dM = self._bN(file)
   _cK = 0
   data = []
   for row in _dM:
    collect()
    _cK += 1
   _dM = self._bN(file)
   cnt = 0
   for i in _dM:
    cnt += 1
    if cnt > _cK - 31:
     data.append(i.replace('\n', ''))
    collect()
   return data
  except Exception as e:
   return []
 def _bN(self, _cB):
  for row in open(_cB, 'r'):
   try:
    yield row
   except StopIteration:
    return
 def _C(self, file):
  _ep = []
  _cc = 0
  _cF = 0
  _ab = 0
  _Z = 0
  try:
   _dM = self._bN(file)
   for line in _dM:
    line = line.replace('\n', '').replace('/', ':').replace('[', '').replace(']', '').replace(',', ':').replace(' ', '').split(':')
    if _cc == 0:
     _cc = int(line[0])
     _cF = int(line[2])
    if _cc != int(line[0]):
     if len(_ep) < 36:
      _ep.append('{}/{}:[{},{}]'.format(_cc, _cF, _ab, _Z))
     else:
      _ep = _ep[1:]
      _ep.append('{}/{}:[{},{}]'.format(_cc, _cF, _ab, _Z))
     _ab = 0
     _Z = 0
     _cc = int(line[0])
     _cF = int(line[2])
    _ab += int(line[3])
    _Z += int(line[4])
    collect()
   if len(_ep) < 36:
    _ep.append('{}/{}:[{},{}]'.format(_cc, _cF, _ab, _Z))
   else:
    _ep = _ep[1:]
    _ep.append('{}/{}:[{},{}]'.format(_cc, _cF, _ab, _Z))
   return _ep
  except Exception as e:
   return []
 def write_data(self, file, data):
  lines = []
  for variable, value in data.items():
   lines.append(('%s:%s\n' % (variable, value)).replace(' ', ''))
  with open(file, 'a+') as f:
   f.write(''.join(lines))
