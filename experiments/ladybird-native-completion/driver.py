# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,re,time
from prepare import BLOCKING_SOURCE
from frame_sync import frame_pattern
spec=importlib.util.spec_from_file_location('completion_blocking_driver',BLOCKING_SOURCE/'driver.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
class Driver(parent.Driver):
 def output(self):
  text=super().output()
  assert not re.search(r'NHTTPS\|CHECK\|completion-[^\r\n]*\|ok=0',text),text[-3500:]
  return text
 def ccheck(self,label,start=0):return self.wait(r'NHTTPS\|CHECK\|completion-'+re.escape(label)+r'\|ok=1',start)
 def csnapshot(self,label):
  # Keep the proven raster/length capture path and distinct result names.
  raw=super().snapshot('completion-'+label)
  old='blocking-completion-'+label;new='completion-'+label
  source=self.stage/f'boot-{self.boot}-{old}.ppm';target=self.stage/f'boot-{self.boot}-{new}.ppm'
  source.rename(target);source.with_suffix('.png').rename(target.with_suffix('.png'))
  self.result['scanout_sha256'][new]=self.result['scanout_sha256'].pop(old)
  return raw
 def cgc(self):
  start=len(self.output());self.keys(['alt','f5'])
  end=self.wait(r'BLOCK\|GC\|pending=0\|attached=1',start);self.wait(frame_pattern(),end)
 def cclick(self,name,start):
  self.wait(r'FORMS\|BOX\|id='+re.escape(name)+r'\|',start)
  boxes=re.findall(r'FORMS\|BOX\|id='+re.escape(name)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',self.output()[start:]);assert boxes
  x,y,w,h=map(float,boxes[-1]);cursor=len(self.output())
  self.q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+y+h/2)*32767/500)}}]});self.wait(frame_pattern(),cursor)
  cursor=len(self.output());before=time.monotonic();self.q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]});self.ccheck('ui-click',cursor)
  return round((time.monotonic()-before)*1000,3)
