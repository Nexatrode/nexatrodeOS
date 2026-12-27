# SPDX-License-Identifier: BSD-2-Clause
import sys,tempfile,unittest
from pathlib import Path
if '--baseline' in sys.argv:
 sys.argv.remove('--baseline')
 class AcknowledgedInput:
  def __init__(self,raw,trace,timeout=55):self.raw=raw
  def send(self,*a):return self.raw.send(*a)
else:
 from input_ack import AcknowledgedInput
KEYS={'events':[{'type':'key','data':{'down':True}},{'type':'key','data':{'down':False}}]}
class Fake:
 def __init__(self,path,output):self.path=path;self.output=output;self.reply={'return':{}};self.calls=[]
 def send(self,*args):
  self.calls.append(args)
  if isinstance(self.output,Exception):raise self.output
  with self.path.open('a') as f:f.write(self.output)
  return self.reply
class Acks(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'trace';self.p.write_text('')
 def tearDown(self):self.tmp.cleanup()
 def wrapper(self,output):
  self.raw=Fake(self.p,output);return AcknowledgedInput(self.raw,self.p,timeout=.03)
 def test_completed_key_batch(self):
  self.p.write_text('INPUT|ACK|sequence=10\n');q=self.wrapper('INPUT|ACK|sequence=12\n');self.assertIs(q.send('input-send-event',KEYS),self.raw.reply)
 def test_redraw_is_not_an_ack(self):
  q=self.wrapper('PAINT|FRAME|phase=100|scroll=0\n')
  with self.assertRaises(TimeoutError):q.send('input-send-event',KEYS)
 def test_partial_batch_is_not_complete(self):
  q=self.wrapper('INPUT|ACK|sequence=1\n')
  with self.assertRaises(TimeoutError):q.send('input-send-event',KEYS)
 def test_ack_after_interleaved_domain_prefix(self):
  self.p.write_text('INPUT|ACK|sequence=6104\n');q=self.wrapper('INPUT|ACK|sequence=6105\nHTTINPUT|ACK|sequence=6106\nPS|START|id=257\n');self.assertIs(q.send('input-send-event',KEYS),self.raw.reply)
 def test_non_keyboard_commands_pass_through(self):
  q=self.wrapper('');self.assertIs(q.send('query-status'),self.raw.reply)
 def test_failed_qmp_command_propagates(self):
  q=self.wrapper(ValueError('qmp failure'))
  with self.assertRaises(ValueError):q.send('input-send-event',KEYS)
 def test_prior_ack_cannot_complete_next_batch(self):
  q=self.wrapper('INPUT|ACK|sequence=2\n');q.send('input-send-event',KEYS);self.raw.output='PAINT|FRAME|phase=100|scroll=0\n'
  with self.assertRaises(TimeoutError):q.send('input-send-event',KEYS)
if __name__=='__main__':unittest.main()
