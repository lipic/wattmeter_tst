import ujson as json
import time
from machine import Pin, UART
from gc import collect
import ulogging
collect()
_bL = {1000: 'I1 I2 I3 U1 U2 U3 P1 P2 P3 S1 S2 S3', 1015: 'F1 F2 F3', 3102: 'E1dP E2dP E3dP E1dN E2dN E3dN W1 W2 W3 R1 R2 R3'}
_dS = 'E1tP E2tP E3tP E1tN E2tN E3tN'
def _fF(raw, i):
 return raw[2 * i] << 8 | raw[2 * i + 1]
def _phases(raw, i):
 return _fF(raw, i) + _fF(raw, i + 1) + _fF(raw, i + 2)
class Wattmeter:
 def __init__(self, wattmeter, setting):
  self.relay = Pin(25, Pin.OUT)
  self.wattmeter_interface = wattmeter
  self._bV = _cq()
  self._aX = _bg()
  self.daily_consumption = 'daily_consumption.dat'
  self._cU = False
  self._bE = False
  self._bz = 0
  self._cM = -1
  self._dy = 0
  self._cj = 0
  self._cN = 0
  self.test = 0
  self._aF = 0
  self.setting = setting
  self._A = 0
  self._bX = False
  self._aC = []
  self._cE = 3
  self._bV.data['ID'] = self.setting.config['ID']
  self._eU = ulogging.getLogger('Wattmeter')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eU.setLevel(ulogging.DEBUG)
  else:
   self._eU.setLevel(ulogging.INFO)
 async def _H(self):
  if self._bE is False and self._cU:
   self._aF = time.time()
   self._bz = int(time.localtime()[4])
   self._dy = int(time.localtime()[2])
   self._cj = int(time.localtime()[1])
   self._cN = int(time.localtime()[0])
   self._bV.data['D'] = self._aX.read_data(self.daily_consumption)
   self._bV.data['M'] = self._aX._B(self.daily_consumption)
   self._bE = True
  self._bV.data['BREAKER'] = self.setting.config['in,MAX-CURRENT-FROM-GRID-A']
  self._bV.data['RUN_TIME'] = int(time.time() - self._aF)
  _aW = str(time.localtime()[0])[-2:]
  self._bV.data['WATTMETER_TIME'] = '{0:02}.{1:02}.{2}  {3:02}:{4:02}:{5:02}'.format(time.localtime()[2], time.localtime()[1], _aW, time.localtime()[3], time.localtime()[4], time.localtime()[5])
  _bt = await self._i(1000, 12) == 'SUCCESS_READ'
  if _bt:
   self._cE = 0
  elif self._cE < 3:
   self._cE += 1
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
   self._az()
  if self._bz != int(time.localtime()[4]):
   records = self._bV.data['Pm']
   if len(records) >= 61:
    records.pop(0)
   records.append(self._bV.data['Em'] * 6)
   records[0] = len(records)
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(100, [1])
   self._bz = int(time.localtime()[4])
   if self._bz % 15 == 0:
    self._bX = False
    self._aC.clear()
   self._aC.append(int(self._bV.data['Em'] / 10))
  if self._cU:
   if self._cM != int(time.localtime()[3]):
    status = await self._i(100, 1)
    async with self.wattmeter_interface as w:
     await w.writeWattmeterRegister(101, [1])
    self._cM = int(time.localtime()[3])
    values = self._bV.data
    records = values['Es']
    if len(records) >= 97:
     for _ in range(4):
      records.pop(0)
    records += (self._cM, values['Eh'], values['En'], values['A'])
    records[0] = len(records)
   else:
    values = self._bV.data
    records = values['Es']
    n = min(len(records), 97)
    records[n - 3] = values['Eh']
    records[n - 2] = values['En']
    records[n - 1] = values['A']
  if self._dy != int(time.localtime()[2]) and self._cU and self._bE:
   status = await self._i(100, 1)
   day = {'{0:02}/{1:02}/{2}'.format(self._cj, self._dy, str(self._cN)[-2:]): [self._bV.data['E1dP'] + self._bV.data['E2dP'] + self._bV.data['E3dP'], self._bV.data['E1dN'] + self._bV.data['E2dN'] + self._bV.data['E3dN']]}
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(102, [1])
   self._cN = int(time.localtime()[0])
   self._cj = int(time.localtime()[1])
   self._dy = int(time.localtime()[2])
   self._aX.write_data(self.daily_consumption, day)
   self._bV.data['D'] = self._aX.read_data(self.daily_consumption, 31)
   self._bV.data['M'] = self._aX._B(self.daily_consumption)
  if not _bt:
   raise Exception('no data from wattmeter ({}x)'.format(self._cE))
 def _bW(self):
  return self._cE < 3
 async def _i(self, reg, length):
  try:
   async with self.wattmeter_interface as w:
    receive_data = await w.readWattmeterRegister(reg, length)
   if receive_data is None or receive_data == 'Null':
    return 'NO_DATA'
   data = self._bV.data
   keys = _bL.get(reg)
   if keys is not None:
    for i, key in enumerate(keys.split()):
     data[key] = _fF(receive_data, i)
   elif reg == 200:
    data['A'] = 1 if str(_fF(receive_data, 0)) == self.setting.config['sw,AC IN ACTIVE: HIGH'] else 0
   elif reg == 2502:
    data['Em'] = _phases(receive_data, 0) - _phases(receive_data, 3)
   elif reg == 2802:
    data['Eh'] = _phases(receive_data, 0)
    data['En'] = _phases(receive_data, 3)
   elif reg == 2902:
    data['EpDP'] = _phases(receive_data, 0)
    data['EpDN'] = _phases(receive_data, 3)
   elif reg == 4000:
    for i, key in enumerate(_dS.split()):
     data[key] = _fF(receive_data, 2 * i + 1) << 16 | _fF(receive_data, 2 * i)
   else:
    return 'Timed out waiting for result.'
   return 'SUCCESS_READ'
  except Exception as e:
   return 'Exception: {}. UART is probably not connected.'.format(e)
 def _M(self):
  if self._bX is False:
   _fG = int(self.setting.config['in,MAX-P-KW']) * 1000
   _en = int(int(self.setting.config['in,MAX-E15-KWH']) * 100)
   p1 = self._bV.data['P1'] - 65536 if self._bV.data['P1'] > 32767 else self._bV.data['P1']
   p2 = self._bV.data['P2'] - 65536 if self._bV.data['P2'] > 32767 else self._bV.data['P2']
   p3 = self._bV.data['P3'] - 65536 if self._bV.data['P3'] > 32767 else self._bV.data['P3']
   _fN = sum([p1, p2, p3])
   e15 = self._aC
   _bd = 0
   for _aC in e15:
    _bd += _aC
   if _bd < -_en or _fN < -_fG:
    self.relay.off()
    self._bV.data['RELAY'] = 0
    self._bX = True
   else:
    self.relay.on()
    self._bV.data['RELAY'] = 1
  else:
   self._A += 1
   self.relay.off()
   if self._A > 40:
    self._bX = False
    self._A = 0
 def _G(self):
  if self.relay.value():
   self.relay.off()
   self._bV.data['RELAY'] = 0
   return False
  else:
   self.relay.on()
   self._bV.data['RELAY'] = 1
   return True
 def _az(self):
  if self.setting.config['sw,WHEN OVERFLOW: RELAY ON'] == '1':
   i1_n = 0
   i2_n = 0
   i3_n = 0
   if self._bV.data['I1'] > 32767:
    i1_n = (self._bV.data['I1'] - 65536) / 100
   if self._bV.data['I2'] > 32767:
    i2_n = (self._bV.data['I2'] - 65536) / 100
   if self._bV.data['I3'] > 32767:
    i3_n = (self._bV.data['I3'] - 65536) / 100
   if i1_n < 0 or i2_n < 0 or i3_n < 0:
    self.relay.on()
   else:
    self.relay.off()
  elif self.setting.config['sw,WHEN AC IN: RELAY ON'] == '1':
   if self._bV.data['A'] == 1:
    self.relay.on()
   else:
    self.relay.off()
  if self.relay.value():
   self._bV.data['RELAY'] = 1
  else:
   self._bV.data['RELAY'] = 0
class _cq:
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
class _bg:
 def read_data(self, file, length=None):
  data = []
  try:
   _eh = self._bU(file)
   _cR = 0
   data = []
   for row in _eh:
    collect()
    _cR += 1
   _eh = self._bU(file)
   cnt = 0
   for i in _eh:
    cnt += 1
    if cnt > _cR - 31:
     data.append(i.replace('\n', ''))
    collect()
   return data
  except Exception as e:
   return []
 def _bU(self, _cJ):
  for row in open(_cJ, 'r'):
   try:
    yield row
   except StopIteration:
    return
 def _B(self, file):
  _eR = []
  _cj = 0
  _cN = 0
  _ad = 0
  _ab = 0
  try:
   _eh = self._bU(file)
   for line in _eh:
    line = line.replace('\n', '').replace('/', ':').replace('[', '').replace(']', '').replace(',', ':').replace(' ', '').split(':')
    if _cj == 0:
     _cj = int(line[0])
     _cN = int(line[2])
    if _cj != int(line[0]):
     if len(_eR) < 36:
      _eR.append('{}/{}:[{},{}]'.format(_cj, _cN, _ad, _ab))
     else:
      _eR = _eR[1:]
      _eR.append('{}/{}:[{},{}]'.format(_cj, _cN, _ad, _ab))
     _ad = 0
     _ab = 0
     _cj = int(line[0])
     _cN = int(line[2])
    _ad += int(line[3])
    _ab += int(line[4])
    collect()
   if len(_eR) < 36:
    _eR.append('{}/{}:[{},{}]'.format(_cj, _cN, _ad, _ab))
   else:
    _eR = _eR[1:]
    _eR.append('{}/{}:[{},{}]'.format(_cj, _cN, _ad, _ab))
   return _eR
  except Exception as e:
   return []
 def write_data(self, file, data):
  lines = []
  for variable, value in data.items():
   lines.append(('%s:%s\n' % (variable, value)).replace(' ', ''))
  with open(file, 'a+') as f:
   f.write(''.join(lines))
