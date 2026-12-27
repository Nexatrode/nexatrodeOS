# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,re,json
from prepare import COMPLETION_SOURCE
from frame_sync import frame_pattern
spec=importlib.util.spec_from_file_location('fragments_completion_driver',COMPLETION_SOURCE/'driver.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
class Driver(parent.Driver):
 def output(self):
  text=super().output();assert not re.search(r'NHTTPS\|CHECK\|(fragment|location)-[^\r\n]*\|ok=0',text),text[-3500:];return text
 def fcheck(self,label,start=0):return self.wait(r'NHTTPS\|CHECK\|fragment-'+re.escape(label)+r'\|ok=1',start)
 def fsnapshot(self,label):
  raw=super().csnapshot('fragment-'+label)
  old='completion-fragment-'+label;new='fragment-'+label
  source=self.stage/f'boot-{self.boot}-{old}.ppm';target=self.stage/f'boot-{self.boot}-{new}.ppm'
  source.rename(target);source.with_suffix('.png').rename(target.with_suffix('.png'))
  self.result['scanout_sha256'][new]=self.result['scanout_sha256'].pop(old);return raw
 def fclick(self,name,start):
  self.wait(r'FORMS\|BOX\|id='+re.escape(name)+r'\|',start)
  rows=re.findall(r'FORMS\|BOX\|id='+re.escape(name)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',self.output()[start:]);assert rows
  x,y,w,h=map(float,rows[-1]);scroll=self.scroll();py=y+h/2-scroll
  for _ in range(30):
   if 8<=py<338:break
   cursor=len(self.output());self.keys(['pgdn' if py>=338 else 'pgup']);self.wait(frame_pattern(),cursor);scroll=self.scroll();py=y+h/2-scroll
  assert 0<=py<346,(name,py,scroll)
  cursor=len(self.output());self.q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+py)*32767/500)}}]});self.wait(frame_pattern(),cursor)
  self.last_click_scroll=self.scroll();cursor=len(self.output());self.q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]});return cursor
 def scroll(self):
  rows=re.findall(r'PAINT\|FRAME\|[^\r\n]*\|scroll=([\d.-]+)',self.output());assert rows;return float(rows[-1])

 def flink(self,name,start):
  self.wait(r'FRAGMENT\|LINK\|id='+re.escape(name)+r'\|',start)
  rows=re.findall(r'FRAGMENT\|LINK\|id='+re.escape(name)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',self.output()[start:]);assert rows
  x,y,w,h=map(float,rows[-1]);py=y+h/2-self.scroll();assert 0<=py<346
  cursor=len(self.output());self.q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+py)*32767/500)}}]});self.wait(frame_pattern(),cursor)
  cursor=len(self.output());self.q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]});return cursor

 def requests(self,path):
  p=self.stage/'requests.jsonl'
  if not p.exists():return 0
  return sum(json.loads(row)['path'].split('?',1)[0]==path for row in p.read_text().splitlines() if row)
