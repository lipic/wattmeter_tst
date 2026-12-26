from main import evse_wifi as wifi
async def save(stations, body):
 count, rows = (body['count'], body['stations'])
 if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
  return wifi._eI('invalid')
 old = stations.setting.links
 rev = stations.setting._dH
 known = {link.get('uid'): link for link in old.values() if link.get('uid')}
 links, _ds, checks = ({}, [], [])
 used, addresses = (set(), set())
 for i, row in enumerate(rows, 1):
  mode, amps = (row['mode'], row['amps'])
  if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
   return wifi._eI('invalid')
  _ds.append(amps)
  if mode == 'rs485':
   continue
  uid, ip = (row['uid'], row['ip'])
  if uid in used or ip in addresses:
   return wifi._eI('duplicate')
  used.add(uid)
  addresses.add(ip)
  _fL = known.get(uid, {})
  key = row.get('key') or _fL.get('key')
  if not isinstance(key, str):
   return wifi._eI('auth')
  link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': wifi._fq(row['name'])}
  links[i] = link
  if link != old.get(i):
   wifi._eJ(ip, stations._dk())
   checks.append((ip, wifi.Client(uid, link['key'])))
 for ip, client in checks:
  try:
   request = client.request()
   client.verify(request, await wifi._fh(ip, request))
  except Exception:
   return wifi._eI('auth')
 if rev != stations.setting._dH:
  return wifi._eI('busy')
 _cN = int(stations.setting.config['in,EVSE-NUMBER'])
 removed = {}
 for i, link in old.items():
  if i > count and link.get('uid') not in used:
   links[i] = link
  if i <= _cN and link.get('uid') not in used:
   removed[i] = link
 try:
  stations.setting._cR(_ds, links)
 except OSError:
  return wifi._eI('save')
 for ip, client in checks:
  stations._cz[client.uid] = ip
 stations._fn.clear()
 if removed:
  stations._fi = wifi._now()
  def stop(i, link):
   return _fB(stations, i, link)
  await stations._eH(removed, stop, stations.setting._dH)
 stations._cz = {uid: ip for uid, ip in stations._cz.items() if uid in used}
 return {'process': True}
async def _fB(stations, i, link):
 ip = wifi._eJ(stations._ip(link), stations._dk())
 client = wifi.Client(link['uid'], link['key'])
 request = client.request()
 nonce, _ = client.verify(request, await wifi._fh(ip, request))
 request = client.request(0, nonce)
 client.verify(request, await wifi._fh(ip, request))
 return True
