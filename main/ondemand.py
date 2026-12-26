import sys
from gc import collect
def load(name):
 collect()
 full = 'main.' + name
 module = __import__(full, None, None, (name,))
 if sys.implementation.name == 'micropython' and sys.implementation.version >= (1, 21):
  sys.modules.pop(full, None)
  try:
   delattr(sys.modules['main'], name)
  except (AttributeError, KeyError):
   pass
 return module
def _eR(*items):
 for _fI, name in items:
  try:
   delattr(_fI, name)
  except Exception:
   pass
