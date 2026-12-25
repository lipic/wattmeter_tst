import modbus
import time
from machine import UART
import uasyncio as asyncio
from machine import Pin
TX_DONE_TIMEOUT_MS = 50
PROBE_TIMEOUT_MS = 85
READ_TIMEOUT_MS = 150
WRITE_TIMEOUT_MS = 100
FRAME_GAP_MS = 5
READ_RETRIES = 1
class Interface:
 def __init__(self, baudrate, lock):
  self.lock = lock
  self.DE = Pin(15, Pin.OUT)
  self.DE.off()
  self.uart = UART(2, baudrate)
  self.uart.init(baudrate, bits=8, parity=None, stop=1)
  self.modbusClient = modbus.Modbus()
  self._has_wait_tx = hasattr(self.uart, 'wait_tx_done')
  self._char_us = 10000000 // baudrate
  self.stats = {'read_ok': 0, 'read_retry': 0, 'read_fail': 0, 'write_ok': 0, 'write_noack': 0}
 async def __aenter__(self):
  await self.lock.acquire()
  return self
 async def __aexit__(self, exc_type, exc_val, exc_tb):
  self.lock.release()
 def __send(self, frame):
  self.uart.read()
  self.DE.off()
  t0 = time.ticks_us()
  self.uart.write(frame)
  if self._has_wait_tx:
   self.uart.wait_tx_done(TX_DONE_TIMEOUT_MS)
  else:
   rest = time.ticks_diff(time.ticks_add(t0, len(frame) * self._char_us + self._char_us // 2), time.ticks_us())
   if rest > 0:
    time.sleep_us(rest)
  self.DE.on()
 async def __receive(self, ID, fce, timeout_ms):
  buf = b''
  frame = None
  deadline = time.ticks_add(time.ticks_ms(), timeout_ms)
  while True:
   n = self.uart.any()
   if n:
    buf += self.uart.read(n)
    start = self.checkMsg(buf, ID, fce)
    if start is not None:
     if fce == 3:
      need = 3 + start[2] + 2 if len(start) > 2 else 255
     else:
      need = 8
     if len(start) >= need:
      frame = start[:need]
      break
   if time.ticks_diff(deadline, time.ticks_ms()) <= 0:
    break
   await asyncio.sleep_ms(2)
  self.DE.off()
  await asyncio.sleep_ms(FRAME_GAP_MS)
  return frame
 async def writeEvseRegister(self, reg, data, ID):
  writeRegs = self.modbusClient.write_regs(reg, data, ID)
  self.__send(writeRegs)
  ack = await self.__receive(ID, 16, WRITE_TIMEOUT_MS)
  try:
   if ack and 0 == self.modbusClient.mbrtu_data_processing(ack, ID):
    self.stats['write_ok'] += 1
    return bytearray([writeRegs[2], writeRegs[3]])
  except Exception:
   pass
  self.stats['write_noack'] += 1
  return None
 async def readOptional(self, reg, length, ID):
  return await self._read(reg, length, ID, True)
 async def readEvseRegister(self, reg, length, ID):
  return await self._read(reg, length, ID, False)
 async def _read(self, reg, length, ID, optional):
  readRegs = self.modbusClient.read_regs(reg, length, ID)
  err = 'no response'
  for attempt in range(1 if optional else READ_RETRIES + 1):
   if attempt:
    self.stats['read_retry'] += 1
   self.__send(readRegs)
   frame = await self.__receive(ID, 3, PROBE_TIMEOUT_MS if optional else READ_TIMEOUT_MS)
   if frame is None:
    err = 'timeout'
    continue
   if frame[2] != 2 * length:
    err = 'wrong byte count'
    continue
   try:
    if 0 == self.modbusClient.mbrtu_data_processing(frame, ID):
     if not optional:
      self.stats['read_ok'] += 1
     return bytearray(frame[3:-2])
   except Exception as e:
    err = str(e)
  if optional:
   return None
  self.stats['read_fail'] += 1
  raise Exception('EVSE{} read {}: {}'.format(ID, reg, err))
 def checkMsg(self, buf, ID, fce):
  for i in range(0, len(buf) - 1):
   if buf[i] == ID and buf[i + 1] == fce:
    return buf[i:]
  return None
