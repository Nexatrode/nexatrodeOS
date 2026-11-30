# SPDX-License-Identifier: BSD-2-Clause
import hashlib,importlib.util,json,os,re,subprocess,time
from prepare import PARSER_SOURCE
from input_keys import keys_for_character
from frame_sync import frame_pattern
spec=importlib.util.spec_from_file_location('blocking_parser_exercise',PARSER_SOURCE/'exercise.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
INLINE_KEYS=parent.INLINE_KEYS;MIXED_KEYS=parent.MIXED_KEYS;ERROR_KEYS=parent.ERROR_KEYS
def exercise(q,trace,stage,boot,*args):
 phase=os.getenv('LADYBIRD_BLOCKING_FOCUSED');assert phase in (None,'core','gates','order','style','head','errors','stop','lifecycle','reload','navigation','reentrant','quota','packaged','packaged-stop')
 assert os.getenv('LADYBIRD_PARSER_FOCUSED') is None
 result=dict(passed=False,development=True,checks=[],scanout_sha256={}) if phase else parent.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['blocking']={}
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(s in text for s in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','LIBWEB|DENY|','SCRIPT|UNHANDLED-EXCEPTION')),text[-3500:]
  assert not re.search(r'NHTTPS\|CHECK\|blocking-[^\r\n]*\|ok=0',text),text[-3500:]
  return text
 def wait(pattern,start=0):
  end=time.monotonic()+55
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return start+m.end()
   time.sleep(.04)
  raise TimeoutError(pattern+': '+output()[-2500:])
 def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 def load(path):
  start=len(output());keys(['ctrl','l']);cursor=wait(frame_pattern(),wait(r'BROWSER\|ADDRESS-FOCUS',start))
  url=path if '://' in path else 'https://10.0.2.2:'+str(json.loads((stage/'fixture.json').read_text())['good_port'])+path
  for char in url:
   names=keys_for_character(char);keys(names)
   for _ in names:cursor=wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
  keys(['ret']);end=wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),end);return start
 wait(r'BROWSER\|READY\|interactive-local-forms');wait(r'HISTORY\|SETTLED[^\r\n]*\n')
 start=load('/blocking-core.html');wait(r'NHTTPS\|CHECK\|blocking-core-done\|ok=1',start)
 for flag in ('core-order','before-tail','current-script'):
  assert 'NHTTPS|CHECK|blocking-'+flag+'|ok=1' in output()[start:];result['blocking'][flag]=True
 assert 'BLOCK|PAUSED|' in output()[start:] and 'BLOCK|EOF|' in output()[start:]
 result['blocking']['paused-resumed']=True
 image=stage/f'boot-{boot}-blocking-core.ppm';q.send('screendump',{'filename':str(image)});raw=image.read_bytes();assert re.match(rb'P6\s+1600\s+1000\s+255\s',raw)
 result['scanout_sha256']['blocking-core']=hashlib.sha256(raw).hexdigest();subprocess.run(['magick',str(image),str(image.with_suffix('.png'))],check=True,timeout=20)
 result['checks'].append('Real ordinary-src parser pause/resume, currentScript and following-DOM ordering')
 if phase!='core':
  from gated_exercise import exercise as gated
  gated(q,trace,stage,boot,result,phase)
 start=load('resource://ladybird-demo/first-page');keys(['f8']);wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
 result['blocking']['retired-realms']=True;result['passed']=True;return result
