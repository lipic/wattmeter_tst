from main import evse_wifi as wifi
async def save(stations, body):
 count, rows = (body['count'], body['stations'])
 if type(count) is not int or not 0 <= count <= 10 or (not isinstance(rows, list)) or (len(rows) != count):
  return wifi._eJ('invalid')
 old = stations.setting.links
 rev = stations.setting._dI
 known = {link.get('uid'): link for link in old.values() if link.get('uid')}
 links, _dt, checks = ({}, [], [])
 used, addresses = (set(), set())
 for i, row in enumerate(rows, 1):
  mode, amps = (row['mode'], row['amps'])
  if mode not in ('wifi', 'rs485') or type(amps) is not int or (not (amps == 0 or 6 <= amps <= (80 if mode == 'wifi' else 99))):
   return wifi._eJ('invalid')
  _dt.append(amps)
  if mode == 'rs485':
   continue
  uid, ip = (row['uid'], row['ip'])
  if uid in used or ip in addresses:
   return wifi._eJ('duplicate')
  used.add(uid)
  addresses.add(ip)
  _fM = known.get(uid, {})
  key = row.get('key') or _fM.get('key')
  if not isinstance(key, str):
   return wifi._eJ('auth')
  link = {'uid': uid, 'ip': ip, 'key': key.lower(), 'name': wifi._fr(row['name'])}
  links[i] = link
  if link != old.get(i):
   wifi._eK(ip, stations._dl())
   checks.append((ip, wifi.Client(uid, link['key'])))
 for ip, client in checks:
  try:
   request = client.request()
   client.verify(request, await wifi._fi(ip, request))
  except Exception:
   return wifi._eJ('auth')
 if rev != stations.setting._dI:
  return wifi._eJ('busy')
 _cO = int(stations.setting.config['in,EVSE-NUMBER'])
 removed = {}
 for i, link in old.items():
  if i > count and link.get('uid') not in used:
   links[i] = link
  if i <= _cO and link.get('uid') not in used:
   removed[i] = link
 try:
  stations.setting._cS(_dt, links)
 except OSError:
  return wifi._eJ('save')
 for ip, client in checks:
  stations._cA[client.uid] = ip
 stations._fo.clear()
 if removed:
  stations._fj = wifi._now()
  def stop(i, link):
   return _fC(stations, i, link)
  await stations._eI(removed, stop, stations.setting._dI)
 stations._cA = {uid: ip for uid, ip in stations._cA.items() if uid in used}
 return {'process': True}
async def _fC(stations, i, link):
 ip = wifi._eK(stations._ip(link), stations._dl())
 client = wifi.Client(link['uid'], link['key'])
 request = client.request()
 nonce, _ = client.verify(request, await wifi._fi(ip, request))
 request = client.request(0, nonce)
 client.verify(request, await wifi._fi(ip, request))
 return True
