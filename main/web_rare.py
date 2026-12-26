import picoweb
import ujson as json
from gc import collect
from machine import reset
def modbus_rw(app, req, resp):
 collect()
 if req.method == 'POST':
  _cF = {'process': 0, 'value': 'Bad request'}
  i = await app._cO(req)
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
      async with app._eu as w:
       done = await w.readWattmeterRegister(reg, 1)
     else:
      async with app._ej as e:
       done = await e.readEvseRegister(reg, 1, _id)
    elif req_type == 'write':
     if _id == 0:
      async with app._eu as w:
       done = await w.writeWattmeterRegister(reg, [data])
     else:
      async with app._ej as e:
       done = await e.writeEvseRegister(reg, [data], _id)
    if done is not None:
     _cF = {'process': 1, 'value': int(done[0] << 8 | done[1])}
    elif req_type in ('read', 'write'):
     _cF = {'process': 0, 'value': 'Error during {} register'.format('reading' if req_type == 'read' else 'writing')}
   except Exception as e:
    _cF = {'process': 0, 'value': str(e)}
  yield from picoweb.start_response(resp, 'application/json')
  yield from resp.awrite(json.dumps(_cF))
def update_wificlient(app, req, resp):
 collect()
 if req.method == 'POST':
  _cF = {}
  i = await app._cO(req)
  if i is None or not i.get('ssid'):
   yield from picoweb.jsonify(resp, {'process': 0, 'ip': app._cf})
   return
  if i['ssid'] == 'no_wifi':
   with open('wifi.dat', 'w') as f:
    f.write('')
   reset()
  else:
   _cF = await app.wifi_manager.handle_configure(i['ssid'], i.get('password') or '')
   app._cf = app.wifi_manager.getIp()
   _cF = {'process': _cF, 'ip': app._cf}
   yield from picoweb.start_response(resp, 'application/json')
   yield from resp.awrite(json.dumps(_cF))
 else:
  client = app.wifi_manager.getSSID()
  _cF = {}
  for i in client:
   if client[i] > -86 and len(i) > 0:
    _cF[i] = client[i]
  _cF['connectSSID'] = app.wifi_manager.getCurrentConnectSSID()
  _cF['no_wifi'] = 0
  yield from picoweb.start_response(resp, 'application/json')
  yield from resp.awrite(json.dumps(_cF))
