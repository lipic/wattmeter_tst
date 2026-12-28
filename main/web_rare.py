import picoweb
import ujson as json
from gc import collect
from machine import reset
def modbus_rw(app, req, resp):
 collect()
 if req.method == 'POST':
  _cG = {'process': 0, 'value': 'Bad request'}
  i = await app._cP(req)
  try:
   reg = int(i['reg'])
   _id = int(i['id'])
   data = int(i.get('value', 0))
   req_type = i['type']
  except Exception:
   req_type = None
  if req_type is not None:
   try:
    done = None
    if req_type == 'read':
     if _id == 0:
      async with app._ev as w:
       done = await w.readWattmeterRegister(reg, 1)
     else:
      async with app._ek as e:
       done = await e.readEvseRegister(reg, 1, _id)
    elif req_type == 'write':
     if _id == 0:
      async with app._ev as w:
       done = await w.writeWattmeterRegister(reg, [data])
     else:
      async with app._ek as e:
       done = await e.writeEvseRegister(reg, [data], _id)
    if done is not None:
     _cG = {'process': 1, 'value': int(done[0] << 8 | done[1])}
    elif req_type in ('read', 'write'):
     _cG = {'process': 0, 'value': 'Error during {} register'.format('reading' if req_type == 'read' else 'writing')}
   except Exception as e:
    _cG = {'process': 0, 'value': str(e)}
  yield from picoweb.start_response(resp, 'application/json')
  yield from resp.awrite(json.dumps(_cG))
def update_wificlient(app, req, resp):
 collect()
 if req.method == 'POST':
  _cG = {}
  i = await app._cP(req)
  if i is None or not i.get('ssid'):
   yield from picoweb.jsonify(resp, {'process': 0, 'ip': app._cg})
   return
  if i['ssid'] == 'no_wifi':
   with open('wifi.dat', 'w') as f:
    f.write('')
   reset()
  else:
   _cG = await app.wifi_manager.handle_configure(i['ssid'], i.get('password') or '')
   app._cg = app.wifi_manager.getIp()
   _cG = {'process': _cG, 'ip': app._cg}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cG))
 else:
  client = app.wifi_manager.getSSID()
  _cG = {}
  for i in client:
   if client[i] > -86 and len(i) > 0:
    _cG[i] = client[i]
  _cG['connectSSID'] = app.wifi_manager.getCurrentConnectSSID()
  _cG['no_wifi'] = 0
  yield from picoweb.start_response(resp, 'application/json')
  yield from resp.awrite(json.dumps(_cG))
