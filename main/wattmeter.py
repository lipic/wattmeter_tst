import ujson as json
import time
from machine import Pin, UART
from gc import collect
import ulogging
collect()
_bM = {1000: 'I1 I2 I3 U1 U2 U3 P1 P2 P3 S1 S2 S3', 1015: 'F1 F2 F3', 3102: 'E1dP E2dP E3dP E1dN E2dN E3dN W1 W2 W3 R1 R2 R3'}
_dR = 'E1tP E2tP E3tP E1tN E2tN E3tN'
def _fy(raw, i):
 return raw[2 * i] << 8 | raw[2 * i + 1]
def _phases(raw, i):
 return _fy(raw, i) + _fy(raw, i + 1) + _fy(raw, i + 2)
class Wattmeter:
 def __init__(self, wattmeter, setting):
  self.relay = Pin(25, Pin.OUT)
  self.wattmeter_interface = wattmeter
  self._bW = _cr()
  self._aY = _bh()
  self.daily_consumption = 'daily_consumption.dat'
  self._cX = False
  self._bF = False
  self._bA = 0
  self._cO = -1
  self._dA = 0
  self._ck = 0
  self._cP = 0
  self.test = 0
  self._aH = 0
  self.setting = setting
  self._C = 0
  self._bY = False
  self._aE = []
  self._cG = 3
  self._bW.data['ID'] = self.setting.config['ID']
  self._eP = ulogging.getLogger('Wattmeter')
  if int(self.setting.config['sw,TESTING SOFTWARE']) == 1:
   self._eP.setLevel(ulogging.DEBUG)
  else:
   self._eP.setLevel(ulogging.INFO)
 async def _K(self):
  if self._bF is False and self._cX:
   self._aH = time.time()
   self._bA = int(time.localtime()[4])
   self._dA = int(time.localtime()[2])
   self._ck = int(time.localtime()[1])
   self._cP = int(time.localtime()[0])
   self._bW.data['D'] = self._aY.read_data(self.daily_consumption)
   self._bW.data['M'] = self._aY._D(self.daily_consumption)
   self._bF = True
  self._bW.data['BREAKER'] = self.setting.config['in,MAX-CURRENT-FROM-GRID-A']
  self._bW.data['RUN_TIME'] = int(time.time() - self._aH)
  _aX = str(time.localtime()[0])[-2:]
  self._bW.data['WATTMETER_TIME'] = '{0:02}.{1:02}.{2}  {3:02}:{4:02}:{5:02}'.format(time.localtime()[2], time.localtime()[1], _aX, time.localtime()[3], time.localtime()[4], time.localtime()[5])
  _bu = await self._k(1000, 12) == 'SUCCESS_READ'
  if _bu:
   self._cG = 0
  elif self._cG < 3:
   self._cG += 1
  await self._k(2502, 6)
  await self._k(2802, 6)
  await self._k(3102, 12)
  await self._k(2902, 6)
  await self._k(1015, 3)
  await self._k(4000, 12)
  await self._k(200, 1)
  if self.setting.config['sw,P-E15-GUARD'] == '1':
   self._P()
  else:
   self._aB()
  if self._bA != int(time.localtime()[4]):
   if len(self._bW.data['Pm']) < 61:
    self._bW.data['Pm'].append(self._bW.data['Em'] * 6)
   else:
    self._bW.data['Pm'] = self._bW.data['Pm'][1:]
    self._bW.data['Pm'].append(self._bW.data['Em'] * 6)
   self._bW.data['Pm'][0] = len(self._bW.data['Pm'])
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(100, [1])
   self._bA = int(time.localtime()[4])
   if self._bA % 15 == 0:
    self._bY = False
    self._aE.clear()
   self._aE.append(int(self._bW.data['Em'] / 10))
  if self._cX:
   if self._cO != int(time.localtime()[3]):
    status = await self._k(100, 1)
    async with self.wattmeter_interface as w:
     await w.writeWattmeterRegister(101, [1])
    self._cO = int(time.localtime()[3])
    values = self._bW.data
    records = values['Es']
    if len(records) >= 97:
     records = records[4:]
    records += (self._cO, values['Eh'], values['En'], values['A'])
    records[0] = len(records)
    values['Es'] = records
   else:
    values = self._bW.data
    records = values['Es']
    n = min(len(records), 97)
    records[n - 3] = values['Eh']
    records[n - 2] = values['En']
    records[n - 1] = values['A']
  if self._dA != int(time.localtime()[2]) and self._cX and self._bF:
   status = await self._k(100, 1)
   day = {'{0:02}/{1:02}/{2}'.format(self._ck, self._dA, str(self._cP)[-2:]): [self._bW.data['E1dP'] + self._bW.data['E2dP'] + self._bW.data['E3dP'], self._bW.data['E1dN'] + self._bW.data['E2dN'] + self._bW.data['E3dN']]}
   async with self.wattmeter_interface as w:
    await w.writeWattmeterRegister(102, [1])
   self._cP = int(time.localtime()[0])
   self._ck = int(time.localtime()[1])
   self._dA = int(time.localtime()[2])
   self._aY.write_data(self.daily_consumption, day)
   self._bW.data['D'] = self._aY.read_data(self.daily_consumption, 31)
   self._bW.data['M'] = self._aY._D(self.daily_consumption)
  if not _bu:
   raise Exception('no data from wattmeter ({}x)'.format(self._cG))
 def _bX(self):
  return self._cG < 3
 async def _k(self, reg, length):
  try:
   async with self.wattmeter_interface as w:
    receive_data = await w.readWattmeterRegister(reg, length)
   if receive_data is None or receive_data == 'Null':
    return 'NO_DATA'
   data = self._bW.data
   keys = _bM.get(reg)
   if keys is not None:
    for i, key in enumerate(keys.split()):
     data[key] = _fy(receive_data, i)
   elif reg == 200:
    data['A'] = 1 if str(_fy(receive_data, 0)) == self.setting.config['sw,AC IN ACTIVE: HIGH'] else 0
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
     data[key] = _fy(receive_data, 2 * i + 1) << 16 | _fy(receive_data, 2 * i)
   else:
    return 'Timed out waiting for result.'
   return 'SUCCESS_READ'
  except Exception as e:
   return 'Exception: {}. UART is probably not connected.'.format(e)
 def _P(self):
  if self._bY is False:
   _fz = int(self.setting.config['in,MAX-P-KW']) * 1000
   _ej = int(int(self.setting.config['in,MAX-E15-KWH']) * 100)
   p1 = self._bW.data['P1'] - 65536 if self._bW.data['P1'] > 32767 else self._bW.data['P1']
   p2 = self._bW.data['P2'] - 65536 if self._bW.data['P2'] > 32767 else self._bW.data['P2']
   p3 = self._bW.data['P3'] - 65536 if self._bW.data['P3'] > 32767 else self._bW.data['P3']
   _fG = sum([p1, p2, p3])
   e15 = self._aE
   _be = 0
   for _aE in e15:
    _be += _aE
   if _be < -_ej or _fG < -_fz:
    self.relay.off()
    self._bW.data['RELAY'] = 0
    self._bY = True
   else:
    self.relay.on()
    self._bW.data['RELAY'] = 1
  else:
   self._C += 1
   self.relay.off()
   if self._C > 40:
    self._bY = False
    self._C = 0
 def _I(self):
  if self.relay.value():
   self.relay.off()
   self._bW.data['RELAY'] = 0
   return False
  else:
   self.relay.on()
   self._bW.data['RELAY'] = 1
   return True
 def _aB(self):
  if self.setting.config['sw,WHEN OVERFLOW: RELAY ON'] == '1':
   i1_n = 0
   i2_n = 0
   i3_n = 0
   if self._bW.data['I1'] > 32767:
    i1_n = (self._bW.data['I1'] - 65536) / 100
   if self._bW.data['I2'] > 32767:
    i2_n = (self._bW.data['I2'] - 65536) / 100
   if self._bW.data['I3'] > 32767:
    i3_n = (self._bW.data['I3'] - 65536) / 100
   if i1_n < 0 or i2_n < 0 or i3_n < 0:
    self.relay.on()
   else:
    self.relay.off()
  elif self.setting.config['sw,WHEN AC IN: RELAY ON'] == '1':
   if self._bW.data['A'] == 1:
    self.relay.on()
   else:
    self.relay.off()
  if self.relay.value():
   self._bW.data['RELAY'] = 1
  else:
   self._bW.data['RELAY'] = 0
class _cr:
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
class _bh:
 def read_data(self, file, length=None):
  data = []
  try:
   _ed = self._bV(file)
   _cU = 0
   data = []
   for row in _ed:
    collect()
    _cU += 1
   _ed = self._bV(file)
   cnt = 0
   for i in _ed:
    cnt += 1
    if cnt > _cU - 31:
     data.append(i.replace('\n', ''))
    collect()
   return data
  except Exception as e:
   return []
 def _bV(self, _cL):
  for row in open(_cL, 'r'):
   try:
    yield row
   except StopIteration:
    return
 def _D(self, file):
  _eN = []
  _ck = 0
  _cP = 0
  _af = 0
  _ad = 0
  try:
   _ed = self._bV(file)
   for line in _ed:
    line = line.replace('\n', '').replace('/', ':').replace('[', '').replace(']', '').replace(',', ':').replace(' ', '').split(':')
    if _ck == 0:
     _ck = int(line[0])
     _cP = int(line[2])
    if _ck != int(line[0]):
     if len(_eN) < 36:
      _eN.append('{}/{}:[{},{}]'.format(_ck, _cP, _af, _ad))
     else:
      _eN = _eN[1:]
      _eN.append('{}/{}:[{},{}]'.format(_ck, _cP, _af, _ad))
     _af = 0
     _ad = 0
     _ck = int(line[0])
     _cP = int(line[2])
    _af += int(line[3])
    _ad += int(line[4])
    collect()
   if len(_eN) < 36:
    _eN.append('{}/{}:[{},{}]'.format(_ck, _cP, _af, _ad))
   else:
    _eN = _eN[1:]
    _eN.append('{}/{}:[{},{}]'.format(_ck, _cP, _af, _ad))
   return _eN
  except Exception as e:
   return []
 def write_data(self, file, data):
  lines = []
  for variable, value in data.items():
   lines.append(('%s:%s\n' % (variable, value)).replace(' ', ''))
  with open(file, 'a+') as f:
   f.write(''.join(lines))
