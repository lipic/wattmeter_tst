import ujson as json
import time
from machine import Pin, UART
from gc import collect
import ulogging
collect()
_bH = {1000: 'I1 I2 I3 U1 U2 U3 P1 P2 P3 S1 S2 S3', 1015: 'F1 F2 F3', 3102: 'E1dP E2dP E3dP E1dN E2dN E3dN W1 W2 W3 R1 R2 R3'}
_dF = 'E1tP E2tP E3tP E1tN E2tN E3tN'
def _fe(raw, i):
 return raw[2 * i] << 8 | raw[2 * i + 1]
def _phases(raw, i):
 return _fe(raw, i) + _fe(raw, i + 1) + _fe(raw, i + 2)
class Wattmeter:
 def __init__(self, wattmeter, setting):
  self.relay = Pin(25, Pin.OUT)
  self.wattmeter_interface = wattmeter
  self._bQ = _cl()
  self._aU = _bd()
  self.daily_consumption = 'daily_consumption.dat'
  self._cP = False
  self._bA = False
  self._bu = 0
  self._cG = -1
  self._dp = 0
  self._ce = 0
  self._cH = 0
  self.test = 0
  self._aD = 0
  self.setting = setting
  self._B = 0
  self._bS = False
  self._aA = []
  self._cy = 3
  self._bQ.data['ID'] = self.setting.config['ID']
  self._ew = ulogging.getLogger('Wattmeter')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._ew.setLevel(ulogging.DEBUG)
  else:
   self._ew.setLevel(ulogging.INFO)
 async def _I(self):
  if self._bA is False and self._cP:
   self._aD = time.time()
   self._bu = int(time.localtime()[4])
   self._dp = int(time.localtime()[2])
   self._ce = int(time.localtime()[1])
   self._cH = int(time.localtime()[0])
   self._bQ.data['D'] = self._aU.read_data(self.daily_consumption)
   self._bQ.data['M'] = self._aU._C(self.daily_consumption)
   self._bA = True
  self._bQ.data['BREAKER'] = self.setting.config['in,MAX-CURRENT-FROM-GRID-A']
  self._bQ.data['RUN_TIME'] = int(time.time() - self._aD)
  _aT = str(time.localtime()[0])[-2:]
  self._bQ.data['WATTMETER_TIME'] = '{0:02}.{1:02}.{2}  {3:02}:{4:02}:{5:02}'.format(time.localtime()[2], time.localtime()[1], _aT, time.localtime()[3], time.localtime()[4], time.localtime()[5])
  _bp = await self._k(1000, 12) == 'SUCCESS_READ'
  if _bp:
   self._cy = 0
  elif self._cy < 3:
   self._cy += 1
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
   self._ax()
  if self._bu != int(time.localtime()[4]):
   if len(self._bQ.data['Pm']) < 61:
    self._bQ.data['Pm'].append(self._bQ.data['Em'] * 6)
   else:
    self._bQ.data['Pm'] = self._bQ.data['Pm'][1:]
    self._bQ.data['Pm'].append(self._bQ.data['Em'] * 6)
   self._bQ.data['Pm'][0] = len(self._bQ.data['Pm'])
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(100, [1])
   self._bu = int(time.localtime()[4])
   if self._bu % 15 == 0:
    self._bS = False
    self._aA.clear()
   self._aA.append(int(self._bQ.data['Em'] / 10))
  if self._cP:
   if self._cG != int(time.localtime()[3]):
    status = await self._k(100, 1)
    async with self.wattmeter_interface as w:
     await w.writeWattmeterRegister(101, [1])
    self._cG = int(time.localtime()[3])
    values = self._bQ.data
    records = values['Es']
    if len(records) >= 97:
     records = records[4:]
    records += (self._cG, values['Eh'], values['En'], values['A'])
    records[0] = len(records)
    values['Es'] = records
   else:
    values = self._bQ.data
    records = values['Es']
    n = min(len(records), 97)
    records[n - 3] = values['Eh']
    records[n - 2] = values['En']
    records[n - 1] = values['A']
  if self._dp != int(time.localtime()[2]) and self._cP and self._bA:
   status = await self._k(100, 1)
   day = {'{0:02}/{1:02}/{2}'.format(self._ce, self._dp, str(self._cH)[-2:]): [self._bQ.data['E1dP'] + self._bQ.data['E2dP'] + self._bQ.data['E3dP'], self._bQ.data['E1dN'] + self._bQ.data['E2dN'] + self._bQ.data['E3dN']]}
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(102, [1])
   self._cH = int(time.localtime()[0])
   self._ce = int(time.localtime()[1])
   self._dp = int(time.localtime()[2])
   self._aU.write_data(self.daily_consumption, day)
   self._bQ.data['D'] = self._aU.read_data(self.daily_consumption, 31)
   self._bQ.data['M'] = self._aU._C(self.daily_consumption)
  if not _bp:
   raise Exception('no data from wattmeter ({}x)'.format(self._cy))
 def _bR(self):
  return self._cy < 3
 async def _k(self, reg, length):
  try:
   async with self.wattmeter_interface as w:
    receive_data = await w.readWattmeterRegister(reg, length)
   if receive_data is None or receive_data == 'Null':
    return 'NO_DATA'
   data = self._bQ.data
   keys = _bH.get(reg)
   if keys is not None:
    for i, key in enumerate(keys.split()):
     data[key] = _fe(receive_data, i)
   elif reg == 200:
    data['A'] = 1 if str(_fe(receive_data, 0)) == self.setting.config['sw,AC IN ACTIVE: HIGH'] else 0
   elif reg == 2502:
    data['Em'] = _phases(receive_data, 0) - _phases(receive_data, 3)
   elif reg == 2802:
    data['Eh'] = _phases(receive_data, 0)
    data['En'] = _phases(receive_data, 3)
   elif reg == 2902:
    data['EpDP'] = _phases(receive_data, 0)
    data['EpDN'] = _phases(receive_data, 3)
   elif reg == 4000:
    for i, key in enumerate(_dF.split()):
     data[key] = _fe(receive_data, 2 * i + 1) << 16 | _fe(receive_data, 2 * i)
   else:
    return 'Timed out waiting for result.'
   return 'SUCCESS_READ'
  except Exception as e:
   return 'Exception: {}. UART is probably not connected.'.format(e)
 def _N(self):
  if self._bS is False:
   _ff = int(self.setting.config['in,MAX-P-KW']) * 1000
   _dU = int(int(self.setting.config['in,MAX-E15-KWH']) * 100)
   p1 = self._bQ.data['P1'] - 65536 if self._bQ.data['P1'] > 32767 else self._bQ.data['P1']
   p2 = self._bQ.data['P2'] - 65536 if self._bQ.data['P2'] > 32767 else self._bQ.data['P2']
   p3 = self._bQ.data['P3'] - 65536 if self._bQ.data['P3'] > 32767 else self._bQ.data['P3']
   _fl = sum([p1, p2, p3])
   e15 = self._aA
   _ba = 0
   for _aA in e15:
    _ba += _aA
   if _ba < -_dU or _fl < -_ff:
    self.relay.off()
    self._bQ.data['RELAY'] = 0
    self._bS = True
   else:
    self.relay.on()
    self._bQ.data['RELAY'] = 1
  else:
   self._B += 1
   self.relay.off()
   if self._B > 40:
    self._bS = False
    self._B = 0
 def _G(self):
  if self.relay.value():
   self.relay.off()
   self._bQ.data['RELAY'] = 0
   return False
  else:
   self.relay.on()
   self._bQ.data['RELAY'] = 1
   return True
 def _ax(self):
  if self.setting.config['sw,WHEN OVERFLOW: RELAY ON'] == '1':
   i1_n = 0
   i2_n = 0
   i3_n = 0
   if self._bQ.data['I1'] > 32767:
    i1_n = (self._bQ.data['I1'] - 65536) / 100
   if self._bQ.data['I2'] > 32767:
    i2_n = (self._bQ.data['I2'] - 65536) / 100
   if self._bQ.data['I3'] > 32767:
    i3_n = (self._bQ.data['I3'] - 65536) / 100
   if i1_n < 0 or i2_n < 0 or i3_n < 0:
    self.relay.on()
   else:
    self.relay.off()
  elif self.setting.config['sw,WHEN AC IN: RELAY ON'] == '1':
   if self._bQ.data['A'] == 1:
    self.relay.on()
   else:
    self.relay.off()
  if self.relay.value():
   self._bQ.data['RELAY'] = 1
  else:
   self._bQ.data['RELAY'] = 0
class _cl:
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
class _bd:
 def read_data(self, file, length=None):
  data = []
  try:
   _dO = self._bP(file)
   _cM = 0
   data = []
   for row in _dO:
    collect()
    _cM += 1
   _dO = self._bP(file)
   cnt = 0
   for i in _dO:
    cnt += 1
    if cnt > _cM - 31:
     data.append(i.replace('\n', ''))
    collect()
   return data
  except Exception as e:
   return []
 def _bP(self, _cD):
  for row in open(_cD, 'r'):
   try:
    yield row
   except StopIteration:
    return
 def _C(self, file):
  _eu = []
  _ce = 0
  _cH = 0
  _ac = 0
  _aa = 0
  try:
   _dO = self._bP(file)
   for line in _dO:
    line = line.replace('\n', '').replace('/', ':').replace('[', '').replace(']', '').replace(',', ':').replace(' ', '').split(':')
    if _ce == 0:
     _ce = int(line[0])
     _cH = int(line[2])
    if _ce != int(line[0]):
     if len(_eu) < 36:
      _eu.append('{}/{}:[{},{}]'.format(_ce, _cH, _ac, _aa))
     else:
      _eu = _eu[1:]
      _eu.append('{}/{}:[{},{}]'.format(_ce, _cH, _ac, _aa))
     _ac = 0
     _aa = 0
     _ce = int(line[0])
     _cH = int(line[2])
    _ac += int(line[3])
    _aa += int(line[4])
    collect()
   if len(_eu) < 36:
    _eu.append('{}/{}:[{},{}]'.format(_ce, _cH, _ac, _aa))
   else:
    _eu = _eu[1:]
    _eu.append('{}/{}:[{},{}]'.format(_ce, _cH, _ac, _aa))
   return _eu
  except Exception as e:
   return []
 def write_data(self, file, data):
  lines = []
  for variable, value in data.items():
   lines.append(('%s:%s\n' % (variable, value)).replace(' ', ''))
  with open(file, 'a+') as f:
   f.write(''.join(lines))
