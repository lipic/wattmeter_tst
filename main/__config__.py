from collections import OrderedDict
import os
import json
from gc import collect
collect()
_bL = ('1', 'true', 'on', 'yes')
_bi = ('0', 'false', 'off', 'no')
_cZ = 'cfg:'
_cq = 'ram,EVSE'
_ff = '_evse_wifi_'
_as = ('ERRORS',)
def _aZ(value, default=False):
 if value is None:
  return default
 if isinstance(value, bool):
  return value
 if isinstance(value, int):
  return value != 0
 try:
  text = str(value).strip().lower()
 except Exception:
  return default
 if text in _bL:
  return True
 if text in _bi:
  return False
 try:
  return int(float(text)) != 0
 except Exception:
  return default
def _ab(variable, value):
 if isinstance(value, bool):
  text = '1' if value else '0'
 else:
  text = str(value).strip()
 if variable.startswith('sw,') or variable == 'DHCP':
  low = text.lower()
  if low in _bL:
   return '1'
  if low in _bi:
   return '0'
  try:
   return '1' if int(float(text)) != 0 else '0'
  except Exception:
   return None
 if ';' in text or '\n' in text or '\r' in text:
  return None
 if variable == 'ID' and (not _cy(text)):
  return None
 if variable.startswith('in,') or variable.startswith('inp,'):
  number = _bP(text)
  if number is None:
   return None
  if variable == 'in,EVSE-NUMBER' and (not 0 <= number <= 10):
   return None
  if variable.startswith('inp,EVSE') and (number < 0 or 0 < number < 6):
   return None
  return str(number)
 return text
def _cy(value):
 return 4 <= len(value) <= 22
def _bP(text):
 try:
  number = float(text)
  if number != int(number):
   return None
  return int(number)
 except Exception:
  return None
def _dr():
 try:
  for name in os.listdir():
   if name.startswith('rev_') or name.startswith('tst_'):
    return name[4:]
 except OSError as e:
  pass
 return '0.0'
class Config:
 def __init__(self):
  self.config = OrderedDict()
  self.config['bt,RESET WATTMETER'] = '0'
  self.config['sw,AUTOMATIC UPDATE'] = '1'
  self.config['txt,ACTUAL SW VERSION'] = '0'
  self.config['sw,ENABLE CHARGING'] = '1'
  self.config['in,MAX-CURRENT-FROM-GRID-A'] = '25'
  self.config['in,TIME-ZONE'] = '2'
  self.config['in,EVSE-NUMBER'] = '1'
  self.config['in,PV-GRID-ASSIST-A'] = '0'
  self.config['in,MAX-P-KW'] = '40'
  self.config['in,MAX-E15-KWH'] = '10'
  self.config['btn,PHOTOVOLTAIC'] = '0'
  self.config['sw,ENABLE BALANCING'] = '1'
  self.config['sw,WHEN AC IN: RELAY ON'] = '0'
  self.config['sw,WHEN OVERFLOW: RELAY ON'] = '0'
  self.config['sw,WHEN AC IN: CHARGING'] = '0'
  self.config['sw,AC IN ACTIVE: HIGH'] = '0'
  self.config['sw,TESTING SOFTWARE'] = '0'
  self.config['sw,Wi-Fi AP'] = '1'
  self.config['sw,MODBUS-TCP'] = '0'
  self.config['sw,P-E15-GUARD'] = '0'
  self.config['ERRORS'] = '0'
  self.config['ID'] = '0'
  self.config['chargeMode'] = '0'
  self.config['inp,EVSE1'] = '6'
  self.config['inp,EVSE2'] = '6'
  self.config['inp,EVSE3'] = '6'
  self.config['inp,EVSE4'] = '6'
  self.config['inp,EVSE5'] = '6'
  self.config['inp,EVSE6'] = '6'
  self.config['inp,EVSE7'] = '6'
  self.config['inp,EVSE8'] = '6'
  self.config['inp,EVSE9'] = '6'
  self.config['inp,EVSE10'] = '6'
  self.config['DHCP'] = '1'
  self.config['STATIC_IP'] = '192.168.0.130'
  self.config['DNS'] = '100.100.100.100'
  self.config['MASK'] = '255.255.255.0'
  self.config['GATEWAY'] = '192.168.0.1'
  self.config['in,AC-IN-MAX-CURRENT-FROM-GRID-A'] = '25'
  self.defaults = [key for key in self.config if self.config[key] == '1' and (key.startswith('sw,') or key == 'DHCP')]
  self._I = 'setting.dat'
  self._bg = 'setting.dat.tmp'
  self.ram = {}
  self.links = {}
  self._dH = 0
  self.loaded = False
  self.handle_configure('txt,ACTUAL SW VERSION', _dr())
 def _cd(self, variable, default=False):
  return _aZ(self.config.get(variable), default)
 def _N(self, _ei):
  limit = int(self.config['inp,EVSE{}'.format(_ei)])
  if _ei in self.links and limit > 80:
   return 0
  if limit < 6:
   return 0
  value = self.ram.get(_cq + str(_ei))
  if value is None or value > limit:
   return limit
  return value
 def _ek(self):
  ram = {}
  for i in range(1, 10 + 1):
   ram[_cq + str(i)] = str(self._N(i))
  return ram
 def _do(self, variable, value):
  try:
   _ei = int(variable[len(_cq):])
   current = int(float(str(value).strip()))
  except Exception:
   return False
  if not 1 <= _ei <= 10:
   return False
  limit = int(self.config['inp,EVSE{}'.format(_ei)])
  if current < 6 or current > limit:
   return False
  if current == limit:
   self.ram.pop(variable, None)
  else:
   self.ram[variable] = current
  return True
 def getConfig(self):
  setting = {}
  try:
   setting = self._ba()
  except OSError:
   setting = {}
  if len(setting) != len(self.config):
   for i in self.config:
    if i in setting and i not in _as:
     if self.config[i] != setting[i]:
      self.config[i] = setting[i]
   setting = {}
  _ae = False
  for i in self.config:
   if i in setting:
    if i not in _as and self.config[i] != setting[i]:
     self.config[i] = setting[i]
   else:
    setting[i] = self.config[i]
    _ae = True
  fixed = False
  for i in self.config:
   if i.startswith('sw,') or i == 'DHCP':
    default = i in self.defaults
    _cC = '1' if _aZ(self.config[i], default) else '0'
    if self.config[i] != _cC:
     self.config[i] = _cC
     setting[i] = _cC
     fixed = True
  if _ae or fixed:
   self._aI(setting)
  self.loaded = True
  if not _cy(self.config['ID']):
   id = bytearray(os.urandom(4))
   _eY = ''
   for i in range(0, len(id)):
    _eY += str(int(id[i]))
   self.config['ID'] = _eY[-5:]
   self.handle_configure('ID', self.config['ID'])
  return self.config
 def handle_configure(self, variable, value):
  try:
   if not isinstance(variable, str) or not variable or variable.startswith(_ff) or any((c in variable for c in ';\r\n')):
    return False
   if variable.startswith(_cq):
    ok = self._do(variable, value)
    if ok:
     self._dH += 1
    return ok
   new_value = _ab(variable, value)
   if new_value is None:
    return False
   if self.links:
    if variable == 'in,EVSE-NUMBER' and new_value != self.config[variable]:
     return False
    if variable.startswith('inp,EVSE') and int(variable[8:]) in self.links and (int(new_value) > 80):
     return False
   self._h(variable, new_value)
   if self.loaded:
    old = self.config.get(variable)
    if old is None:
     return False
    if old != new_value:
     self.config[variable] = new_value
     try:
      self._aI(self.config)
     except Exception:
      self.config[variable] = old
      raise
     self._dH += 1
    return True
   try:
    setting = self._ba()
   except OSError:
    setting = {}
   if setting.get(variable) != new_value:
    setting[variable] = new_value
    self._aI(setting)
    self._dH += 1
    self.getConfig()
   elif self.config.get(variable) != new_value:
    self.config[variable] = new_value
   return self.config.get(variable) == new_value
  except Exception as e:
   return False
 def _h(self, variable, value):
  if variable == 'bt,RESET WATTMETER':
   from machine import reset
   reset()
 def _ak(self, path):
  setting = {}
  links = {}
  with open(path) as f:
   for line in f:
    line = line.strip('\n').strip('\r')
    if len(line) == 0:
     continue
    try:
     variable, value = line.split(';', 1)
    except ValueError:
     continue
    if variable.startswith(_ff):
     try:
      index = int(variable[len(_ff):])
     except ValueError:
      continue
     if 1 <= index <= 10:
      try:
       link = json.loads(value)
       links[index] = link if isinstance(link, dict) else {}
      except ValueError:
       links[index] = {}
    else:
     setting[variable] = value
  if links != self.links:
   self.links = links
  return setting
 def _ba(self):
  try:
   return self._ak(self._I)
  except OSError:
   return self._ak(self._bg)
 def _cR(self, amps, links):
  settings = self.config.copy()
  settings['in,EVSE-NUMBER'] = str(len(amps))
  for i, current in enumerate(amps, 1):
   settings['inp,EVSE' + str(i)] = str(current)
  if settings == self.config and links == self.links:
   return
  self._aI(settings, links)
  for i in range(1, 10 + 1):
   if self.links.get(i, {}).get('uid') != links.get(i, {}).get('uid'):
    self.ram.pop(_cq + str(i), None)
  self.config.update(settings)
  self.links = links
  self._dH += 1
 def _aI(self, setting, links=None):
  if links is None:
   links = self.links
  with open(self._bg, 'w') as f:
   for variable, value in setting.items():
    f.write(variable)
    f.write(';')
    f.write(str(value))
    f.write('\n')
   for i, link in links.items():
    f.write(_ff + str(i) + ';' + json.dumps(link) + '\n')
  try:
   os.remove(self._I)
  except OSError:
   pass
  os.rename(self._bg, self._I)
