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
def _eS(*items):
 for _fJ, name in items:
  try:
   delattr(_fJ, name)
  except Exception:
   pass
