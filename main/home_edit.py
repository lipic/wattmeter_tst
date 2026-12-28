import json
import os
_ez = ('auto', 'pv', 'ev', 'heat', 'weather', 'motion', 'phases')
_eC = ('pump', 'aircon', 'washer', 'pool', 'socket')
def _fD(value, low, high):
 return isinstance(value, str) and low <= len(value) <= high and (value.strip() == value) and (not any((ord(c) < 32 or ord(c) == 127 for c in value)))
def _dM(body, local_ip):
 if not isinstance(body, dict) or len(body) != len(_ez) + 1 or any((type(body.get(k)) is not bool for k in _ez)):
  return 'invalid'
 meters = body.get('meters')
 if not isinstance(meters, list) or len(meters) > 10:
  return 'invalid'
 for i, meter in enumerate(meters):
  if not isinstance(meter, dict) or len(meter) != 4 or (not _fD(meter.get('id'), 4, 22)) or (not _fD(meter.get('name'), 1, 36)) or (meter.get('type') not in _eC) or (not local_ip(meter.get('ip'))):
   return 'invalid'
  for j in range(i):
   if meters[j]['ip'] == meter['ip'] or meters[j]['id'] == meter['id']:
    return 'duplicate'
 return None
def _eO(home, config):
 tmp, _eP = (home.path + '.tmp', home.path + '.bak')
 with open(tmp, 'w') as f:
  json.dump(config, f)
 try:
  os.remove(home.path if home._eP or home.config is None else _eP)
 except OSError as e:
  if e.args[0] != 2:
   raise
 if not home._eP and home.config is not None:
  os.rename(home.path, _eP)
  home._eP = True
 os.rename(tmp, home.path)
 home._eP = False
async def save(home, body):
 error = _dM(body, home.lan.local_ip)
 if error or home.busy:
  return {'error': error or 'busy'}
 home.busy = True
 try:
  old = home.config['meters'] if home.config else ()
  for meter in body['meters']:
   if home._fz(meter):
    return {'error': 'self'}
   if any((m['id'] == meter['id'] and m['ip'] == meter['ip'] for m in old)):
    continue
   try:
    peer = await home.lan._dx(home.wifi, meter['ip'])
   except ValueError:
    return {'error': 'invalid'}
   except OSError:
    return {'error': 'offline'}
   if home._fz(peer):
    return {'error': 'self'}
   if peer['id'] != meter['id'] or peer['ip'] != meter['ip']:
    return {'error': 'offline'}
  if body != home.config:
   if home.path:
    try:
     _eO(home, body)
    except OSError:
     return {'error': 'storage'}
   home.config = body
   if old != body['meters']:
    home.samples = {}
    home._cl = 0
    home._fI = {}
    home.lost = False
    home._dJ = None
  return {'config': home.config}
 finally:
  home.busy = False
async def discover(home, query):
 if home.busy:
  return {'meters': [], 'error': 'busy'}
 home.busy = True
 try:
  if query is None:
   rows = await home.lan.discover(home.wifi)
   return {'meters': [m for m in rows if not home._fz(m)]}
  ip = query.get('ip')
  if len(query) != 1 or not home.lan.local_ip(ip):
   return {'meters': [], 'error': 'invalid'}
  if home._fz(query):
   return {'meters': [], 'error': 'self'}
  meter = await home.lan._dx(home.wifi, ip)
  if home._fz(meter):
   return {'meters': [], 'error': 'self'}
  meter['w'] = await home.lan.measure(home.wifi, meter)
  return {'meters': [meter]}
 except ValueError:
  return {'meters': [], 'error': 'invalid'}
 except OSError:
  return {'meters': [], 'error': 'offline'}
 finally:
  home.busy = False
