import binascii
import hashlib
import os
_cU = 12000
_aI = 4000
def _hex(value, size):
 return isinstance(value, str) and len(value) == size and all((c in '0123456789abcdef' for c in value))
def _ep():
 return binascii.hexlify(os.urandom(16)).decode()
class _eE:
 def __init__(self, uid, key):
  if not (isinstance(uid, str) and 12 <= len(uid) <= 32 and _hex(uid, len(uid)) and _hex(key, 32)):
   raise ValueError()
  self.uid = uid
  block = binascii.unhexlify(key) + bytes(48)
  self.inner = bytes((x ^ 54 for x in block))
  self.outer = bytes((x ^ 92 for x in block))
 def _eZ(self, message):
  data = ('vilmio-evse/1|' + self.uid + '|' + message).encode()
  digest = hashlib.sha256(self.inner + data).digest()
  return binascii.hexlify(hashlib.sha256(self.outer + digest).digest()).decode()
 def _dL(self, mac, message):
  if not _hex(mac, 64):
   raise ValueError()
  expected = self._eZ(message)
  diff = 0
  for i in range(64):
   diff |= ord(mac[i]) ^ ord(expected[i])
  if diff:
   raise ValueError()
def _dd(op, nonce, amps):
 if not _hex(nonce, 32) or type(amps) is not int or (not (op == 'status' and amps == -1 or (op == 'set' and (amps == 0 or 6 <= amps <= 80)))):
  raise ValueError()
 return '{}|{}|{}'.format(op, nonce, amps)
def _co(request, challenge, accepted, state):
 if not _hex(challenge, 32) or type(accepted) is not int or accepted not in (0, 1) or (not isinstance(state, (tuple, list))) or (len(state) != 4) or any((type(v) is not int or not 0 <= v <= 65535 for v in state)) or (state[0] not in (0, 1)):
  raise ValueError()
 return 'reply|{}|{}|{}|{}|{}|{}|{}'.format(request, challenge, accepted, state[0], state[1], state[2], state[3])
_dD = ('balance', 'grid', 'solar', 'hdo', 'manual', 'off', 'hold', 'meter', 'waiting')
_dC = _dD + ('', 'ocpp', 'station', 'local', 'target', 'auth', 'fault')
_eD = ('eco', 'fast', 'manual')
def _bN(message, mode):
 if mode not in _eD:
  raise ValueError()
 return message + '|m1|' + mode
def _aR(message, source):
 if source not in _dD:
  raise ValueError()
 return message + '|t1|' + source
def _U(message, values):
 if not isinstance(values, (tuple, list)) or len(values) != 13 or values[0] not in _dC:
  raise ValueError()
 parts = [message, 't1', values[0]]
 for value in values[1:]:
  if value is not None and (type(value) is not int or not -2147483648 <= value <= 4294967295):
   raise ValueError()
  parts.append('-' if value is None else str(value))
 return '|'.join(parts)
def _dK(values):
 reason, managed, cap, power, i1, i2, i3, wh, measured, soc, phases, maximum, ocpp = values
 if managed not in (0, 1) or measured not in (0, 1) or phases not in (None, 1, 3) or (soc is not None and (not 0 <= soc <= 100)) or (wh is not None and wh < 0) or any((v is not None and (not 0 <= v <= 80) for v in (cap, maximum))) or (ocpp is not None and (not 0 <= ocpp <= 65535)) or any((v is not None and (not -32768 <= v <= 32767) for v in (i1, i2, i3))):
  raise ValueError()
 return {'managed': bool(managed), 'cap_a': cap, 'reason': reason, 'power_w': power, 'currents_ca': None if None in (i1, i2, i3) else [i1, i2, i3], 'session_wh': wh, 'measured': bool(measured), 'soc': soc, 'phases': phases, 'local_max_a': maximum, 'ocpp_a': ocpp}
class Client(_eE):
 _dm = False
 telemetry = None
 mode = None
 def request(self, amps=-1, challenge=None, source=None):
  op = 'status' if challenge is None else 'set'
  nonce = _ep() if challenge is None else challenge
  request = _dd(op, nonce, amps)
  body = {'uid': self.uid, 'op': op, 'nonce': nonce, 'amps': amps}
  if op == 'status':
   body['telemetry'] = 1
   body['modes'] = 1
  elif self._dm and source is not None:
   body['source'] = source
   request = _aR(request, source)
  body['mac'] = self._eZ(request)
  return body
 def verify(self, body, reply):
  self.telemetry = None
  if not isinstance(reply, dict):
   raise ValueError()
  challenge, accepted, state = (reply.get('challenge'), reply.get('accepted'), reply.get('state'))
  request = _dd(body['op'], body['nonce'], body['amps'])
  if 'source' in body:
   request = _aR(request, body['source'])
  message = _co(request, challenge, accepted, state)
  if 'source' in body:
   message = _U(message, reply.get('telemetry'))
  elif 'telemetry' in reply:
   if body['op'] != 'status' or type(reply['telemetry']) is not int or reply['telemetry'] != 1:
    raise ValueError()
   message += '|t1'
   if 'mode' in reply:
    message = _bN(message, reply['mode'])
  self._dL(reply.get('mac'), message)
  if body['op'] == 'set' and (accepted != 1 or challenge != body['nonce']):
   raise ValueError()
  if body['op'] == 'status':
   self._dm = 'telemetry' in reply
   self.mode = reply.get('mode') if self._dm else None
  elif 'source' in body:
   self.telemetry = _dK(reply['telemetry'])
  return (challenge, state)
