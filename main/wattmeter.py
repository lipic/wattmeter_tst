import ujson as json
import time
from machine import Pin, UART
from gc import collect
import ulogging
collect()
_bI = {1000: 'I1 I2 I3 U1 U2 U3 P1 P2 P3 S1 S2 S3', 1015: 'F1 F2 F3', 3102: 'E1dP E2dP E3dP E1dN E2dN E3dN W1 W2 W3 R1 R2 R3'}
_dI = 'E1tP E2tP E3tP E1tN E2tN E3tN'
def _fj(raw, i):
 return raw[2 * i] << 8 | raw[2 * i + 1]
def _phases(raw, i):
 return _fj(raw, i) + _fj(raw, i + 1) + _fj(raw, i + 2)
class Wattmeter:
 def __init__(self, wattmeter, setting):
  self.relay = Pin(25, Pin.OUT)
  self.wattmeter_interface = wattmeter
  self._bS = _cn()
  self._aV = _be()
  self.daily_consumption = 'daily_consumption.dat'
  self._cR = False
  self._bB = False
  self._bv = 0
  self._cI = -1
  self._dr = 0
  self._cg = 0
  self._cJ = 0
  self.test = 0
  self._aE = 0
  self.setting = setting
  self._B = 0
  self._bU = False
  self._aB = []
  self._cA = 3
  self._bS.data['ID'] = self.setting.config['ID']
  self._eB = ulogging.getLogger('Wattmeter')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eB.setLevel(ulogging.DEBUG)
  else:
   self._eB.setLevel(ulogging.INFO)
 async def _I(self):
  if self._bB is False and self._cR:
   self._aE = time.time()
   self._bv = int(time.localtime()[4])
   self._dr = int(time.localtime()[2])
   self._cg = int(time.localtime()[1])
   self._cJ = int(time.localtime()[0])
   self._bS.data['D'] = self._aV.read_data(self.daily_consumption)
   self._bS.data['M'] = self._aV._C(self.daily_consumption)
   self._bB = True
  self._bS.data['BREAKER'] = self.setting.config['in,MAX-CURRENT-FROM-GRID-A']
  self._bS.data['RUN_TIME'] = int(time.time() - self._aE)
  _aU = str(time.localtime()[0])[-2:]
  self._bS.data['WATTMETER_TIME'] = '{0:02}.{1:02}.{2}  {3:02}:{4:02}:{5:02}'.format(time.localtime()[2], time.localtime()[1], _aU, time.localtime()[3], time.localtime()[4], time.localtime()[5])
  _bq = await self._k(1000, 12) == 'SUCCESS_READ'
  if _bq:
   self._cA = 0
  elif self._cA < 3:
   self._cA += 1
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
   self._ay()
  if self._bv != int(time.localtime()[4]):
   if len(self._bS.data['Pm']) < 61:
    self._bS.data['Pm'].append(self._bS.data['Em'] * 6)
   else:
    self._bS.data['Pm'] = self._bS.data['Pm'][1:]
    self._bS.data['Pm'].append(self._bS.data['Em'] * 6)
   self._bS.data['Pm'][0] = len(self._bS.data['Pm'])
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(100, [1])
   self._bv = int(time.localtime()[4])
   if self._bv % 15 == 0:
    self._bU = False
    self._aB.clear()
   self._aB.append(int(self._bS.data['Em'] / 10))
  if self._cR:
   if self._cI != int(time.localtime()[3]):
    status = await self._k(100, 1)
    async with self.wattmeter_interface as w:
     await w.writeWattmeterRegister(101, [1])
    self._cI = int(time.localtime()[3])
    values = self._bS.data
    records = values['Es']
    if len(records) >= 97:
     records = records[4:]
    records += (self._cI, values['Eh'], values['En'], values['A'])
    records[0] = len(records)
    values['Es'] = records
   else:
    values = self._bS.data
    records = values['Es']
    n = min(len(records), 97)
    records[n - 3] = values['Eh']
    records[n - 2] = values['En']
    records[n - 1] = values['A']
  if self._dr != int(time.localtime()[2]) and self._cR and self._bB:
   status = await self._k(100, 1)
   day = {'{0:02}/{1:02}/{2}'.format(self._cg, self._dr, str(self._cJ)[-2:]): [self._bS.data['E1dP'] + self._bS.data['E2dP'] + self._bS.data['E3dP'], self._bS.data['E1dN'] + self._bS.data['E2dN'] + self._bS.data['E3dN']]}
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(102, [1])
   self._cJ = int(time.localtime()[0])
   self._cg = int(time.localtime()[1])
   self._dr = int(time.localtime()[2])
   self._aV.write_data(self.daily_consumption, day)
   self._bS.data['D'] = self._aV.read_data(self.daily_consumption, 31)
   self._bS.data['M'] = self._aV._C(self.daily_consumption)
  if not _bq:
   raise Exception('no data from wattmeter ({}x)'.format(self._cA))
 def _bT(self):
  return self._cA < 3
 async def _k(self, reg, length):
  try:
   async with self.wattmeter_interface as w:
    receive_data = await w.readWattmeterRegister(reg, length)
   if receive_data is None or receive_data == 'Null':
    return 'NO_DATA'
   data = self._bS.data
   keys = _bI.get(reg)
   if keys is not None:
    for i, key in enumerate(keys.split()):
     data[key] = _fj(receive_data, i)
   elif reg == 200:
    data['A'] = 1 if str(_fj(receive_data, 0)) == self.setting.config['sw,AC IN ACTIVE: HIGH'] else 0
   elif reg == 2502:
    data['Em'] = _phases(receive_data, 0) - _phases(receive_data, 3)
   elif reg == 2802:
    data['Eh'] = _phases(receive_data, 0)
    data['En'] = _phases(receive_data, 3)
   elif reg == 2902:
    data['EpDP'] = _phases(receive_data, 0)
    data['EpDN'] = _phases(receive_data, 3)
   elif reg == 4000:
    for i, key in enumerate(_dI.split()):
     data[key] = _fj(receive_data, 2 * i + 1) << 16 | _fj(receive_data, 2 * i)
   else:
    return 'Timed out waiting for result.'
   return 'SUCCESS_READ'
  except Exception as e:
   return 'Exception: {}. UART is probably not connected.'.format(e)
 def _N(self):
  if self._bU is False:
   _fk = int(self.setting.config['in,MAX-P-KW']) * 1000
   _dY = int(int(self.setting.config['in,MAX-E15-KWH']) * 100)
   p1 = self._bS.data['P1'] - 65536 if self._bS.data['P1'] > 32767 else self._bS.data['P1']
   p2 = self._bS.data['P2'] - 65536 if self._bS.data['P2'] > 32767 else self._bS.data['P2']
   p3 = self._bS.data['P3'] - 65536 if self._bS.data['P3'] > 32767 else self._bS.data['P3']
   _fr = sum([p1, p2, p3])
   e15 = self._aB
   _bb = 0
   for _aB in e15:
    _bb += _aB
   if _bb < -_dY or _fr < -_fk:
    self.relay.off()
    self._bS.data['RELAY'] = 0
    self._bU = True
   else:
    self.relay.on()
    self._bS.data['RELAY'] = 1
  else:
   self._B += 1
   self.relay.off()
   if self._B > 40:
    self._bU = False
    self._B = 0
 def _G(self):
  if self.relay.value():
   self.relay.off()
   self._bS.data['RELAY'] = 0
   return False
  else:
   self.relay.on()
   self._bS.data['RELAY'] = 1
   return True
 def _ay(self):
  if self.setting.config['sw,WHEN OVERFLOW: RELAY ON'] == '1':
   i1_n = 0
   i2_n = 0
   i3_n = 0
   if self._bS.data['I1'] > 32767:
    i1_n = (self._bS.data['I1'] - 65536) / 100
   if self._bS.data['I2'] > 32767:
    i2_n = (self._bS.data['I2'] - 65536) / 100
   if self._bS.data['I3'] > 32767:
    i3_n = (self._bS.data['I3'] - 65536) / 100
   if i1_n < 0 or i2_n < 0 or i3_n < 0:
    self.relay.on()
   else:
    self.relay.off()
  elif self.setting.config['sw,WHEN AC IN: RELAY ON'] == '1':
   if self._bS.data['A'] == 1:
    self.relay.on()
   else:
    self.relay.off()
  if self.relay.value():
   self._bS.data['RELAY'] = 1
  else:
   self._bS.data['RELAY'] = 0
class _cn:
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
class _be:
 def read_data(self, file, length=None):
  data = []
  try:
   _dS = self._bR(file)
   _cO = 0
   data = []
   for row in _dS:
    collect()
    _cO += 1
   _dS = self._bR(file)
   cnt = 0
   for i in _dS:
    cnt += 1
    if cnt > _cO - 31:
     data.append(i.replace('\n', ''))
    collect()
   return data
  except Exception as e:
   return []
 def _bR(self, _cF):
  for row in open(_cF, 'r'):
   try:
    yield row
   except StopIteration:
    return
 def _C(self, file):
  _ez = []
  _cg = 0
  _cJ = 0
  _ad = 0
  _ab = 0
  try:
   _dS = self._bR(file)
   for line in _dS:
    line = line.replace('\n', '').replace('/', ':').replace('[', '').replace(']', '').replace(',', ':').replace(' ', '').split(':')
    if _cg == 0:
     _cg = int(line[0])
     _cJ = int(line[2])
    if _cg != int(line[0]):
     if len(_ez) < 36:
      _ez.append('{}/{}:[{},{}]'.format(_cg, _cJ, _ad, _ab))
     else:
      _ez = _ez[1:]
      _ez.append('{}/{}:[{},{}]'.format(_cg, _cJ, _ad, _ab))
     _ad = 0
     _ab = 0
     _cg = int(line[0])
     _cJ = int(line[2])
    _ad += int(line[3])
    _ab += int(line[4])
    collect()
   if len(_ez) < 36:
    _ez.append('{}/{}:[{},{}]'.format(_cg, _cJ, _ad, _ab))
   else:
    _ez = _ez[1:]
    _ez.append('{}/{}:[{},{}]'.format(_cg, _cJ, _ad, _ab))
   return _ez
  except Exception as e:
   return []
 def write_data(self, file, data):
  lines = []
  for variable, value in data.items():
   lines.append(('%s:%s\n' % (variable, value)).replace(' ', ''))
  with open(file, 'a+') as f:
   f.write(''.join(lines))
