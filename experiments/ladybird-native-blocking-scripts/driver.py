# SPDX-License-Identifier: BSD-2-Clause
import hashlib,json,re,subprocess,time
from input_keys import keys_for_character
from frame_sync import frame_pattern
class Driver:
 def __init__(self,q,trace,stage,boot,result):self.q=q;self.trace=trace;self.stage=stage;self.boot=boot;self.result=result
 def output(self):
  text=self.trace.read_text(errors='replace') if self.trace.exists() else ''
  assert not any(s in text for s in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','LIBWEB|DENY|','SCRIPT|UNHANDLED-EXCEPTION','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL')),text[-3500:]
  assert not re.search(r'NHTTPS\|CHECK\|blocking-[^\r\n]*\|ok=0',text),text[-3500:]
  return text
 def wait(self,pattern,start=0,timeout=55):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   m=re.search(pattern,self.output()[start:])
   if m:return start+m.end()
   time.sleep(.04)
  raise TimeoutError(pattern+': '+self.output()[-2500:])
 def keys(self,names):self.q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 def address(self,path):
  start=len(self.output());self.keys(['ctrl','l']);cursor=self.wait(frame_pattern(),self.wait(r'BROWSER\|ADDRESS-FOCUS',start))
  url=path if '://' in path else 'https://10.0.2.2:'+str(json.loads((self.stage/'fixture.json').read_text())['good_port'])+path
  for char in url:
   names=keys_for_character(char);self.keys(names)
   for _ in names:cursor=self.wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
  self.keys(['ret']);return start
 def settled(self,start):
  end=self.wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);self.wait(frame_pattern(),end)
 def idle(self,start):
  end=self.wait(r'SITE\|IDLE\|pending=0',start);self.wait(frame_pattern(),end)
 def load(self,path):start=self.address(path);self.settled(start);return start
 def check(self,label,start=0):return self.wait(r'NHTTPS\|CHECK\|blocking-'+re.escape(label)+r'\|ok=1',start)
 def snapshot(self,label):
  p=self.stage/f'boot-{self.boot}-blocking-{label}.ppm';self.q.send('screendump',{'filename':str(p)});raw=p.read_bytes();head=re.match(rb'P6\s+1600\s+1000\s+255\s',raw);assert head
  self.result['scanout_sha256']['blocking-'+label]=hashlib.sha256(raw).hexdigest();subprocess.run(['magick',str(p),str(p.with_suffix('.png'))],check=True,timeout=20);return raw[head.end():]
 def click(self,name,start):
  self.wait(r'FORMS\|BOX\|id='+re.escape(name)+r'\|',start)
  boxes=re.findall(r'FORMS\|BOX\|id='+re.escape(name)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',self.output()[start:]);assert boxes
  x,y,w,h=map(float,boxes[-1]);cursor=len(self.output());self.q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+y+h/2)*32767/500)}}]});self.wait(frame_pattern(),cursor)
  cursor=len(self.output());before=time.monotonic();self.q.send('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}} for down in (True,False)]});self.check('ui-click',cursor)
  return round((time.monotonic()-before)*1000,3)
 def gc(self):
  start=len(self.output());self.keys(['alt','f5']);end=self.wait(r'BLOCK\|GC\|pending=1\|attached=1',start);self.wait(frame_pattern(),end)
