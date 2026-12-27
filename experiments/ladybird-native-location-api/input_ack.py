# SPDX-License-Identifier: BSD-2-Clause
"""Pace native test input on completed guest handlers, never on repaint traffic."""
import re,time
from pathlib import Path
class AcknowledgedInput:
 def __init__(self,raw,trace,timeout=55):
  self.raw=raw;self.trace=Path(trace);self.timeout=timeout;self.position=0;self.partial=b'';self.sequence=0
 def _sequence(self):
  if not self.trace.exists():return self.sequence
  with self.trace.open('rb') as stream:
   stream.seek(self.position)
   while True:
    chunk=stream.read(65536)
    if not chunk:break
    self.position+=len(chunk);chunk=self.partial+chunk
    if b'\n' not in chunk:self.partial=chunk[-4096:];continue
    complete,self.partial=chunk.rsplit(b'\n',1)
    for match in re.finditer(rb'INPUT\|ACK\|sequence=(\d+)\r?(?=\n|$)',complete):
     value=int(match[1]);assert value>=self.sequence,'guest input counter regressed';self.sequence=value
  return self.sequence
 def send(self,command,arguments=None):
  count=sum(event.get('type')=='key' for event in (arguments or {}).get('events',[])) if command=='input-send-event' else 0
  wanted=self._sequence()+count if count else None
  reply=self.raw.send(command) if arguments is None else self.raw.send(command,arguments)
  if wanted is not None:
   deadline=time.monotonic()+self.timeout
   while True:
    if self._sequence()>=wanted:return reply
    if time.monotonic()>=deadline:raise TimeoutError(f'Native input acknowledgment: expected {wanted}, received {self.sequence}')
    time.sleep(.004)
  return reply
 def close(self):return self.raw.close()
