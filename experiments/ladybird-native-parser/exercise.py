# SPDX-License-Identifier: BSD-2-Clause
import hashlib,importlib.util,json,os,re,subprocess,time
from prepare import INLINE_SCRIPTS_SOURCE
from input_keys import keys_for_character
from frame_sync import frame_pattern
spec=importlib.util.spec_from_file_location('parser_inline_exercise',INLINE_SCRIPTS_SOURCE/'exercise.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
INLINE_KEYS=parent.INLINE_KEYS;MIXED_KEYS=parent.MIXED_KEYS;ERROR_KEYS=parent.ERROR_KEYS
def exercise(q,trace,stage,boot,*args):
 focused=os.getenv('LADYBIRD_PARSER_FOCUSED');assert focused in (None,'1')
 assert os.getenv('LADYBIRD_INLINE_SCRIPTS_PHASE') is None
 result=dict(passed=False,development=True,checks=[],scanout_sha256={}) if focused else parent.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['parser']={}
 def output():
  text=trace.read_text(errors='replace') if trace.exists() else ''
  assert not any(s in text for s in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','LIBWEB|DENY|','SCRIPT|UNHANDLED-EXCEPTION')),text[-3500:]
  assert not re.search(r'NHTTPS\|CHECK\|parser-[^\r\n]*\|ok=0',text),text[-3500:]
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
 assert 'PARSER|CHECK|headless-inert-link' in output()
 result['parser']['headless-inert-link']=True
 start=load('/parser-lines.html');wait(r'NHTTPS\|CHECK\|parser-line-done\|ok=1',start)
 for flag in ('line-runtime','line-url','line-done'):
  assert 'NHTTPS|CHECK|parser-'+flag+'|ok=1' in output()[start:];result['parser'][flag]=True
 assert 'PARSER|UPSTREAM|attached' in output()[start:] and 'PARSER|UPSTREAM|detached|retired=0' in output()[start:]
 result['parser']['actual-controller']=True
 path=stage/f'boot-{boot}-parser-lines.ppm';q.send('screendump',{'filename':str(path)});raw=path.read_bytes();assert re.match(rb'P6\s+1600\s+1000\s+255\s',raw)
 result['scanout_sha256']['parser-lines']=hashlib.sha256(raw).hexdigest();subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20)
 result['checks'].append('Real upstream HTMLParser ownership and exact HTML source-line ErrorEvent, with subsequent script recovery')
 start=load('/parser-noscript.html');wait(r'NHTTPS\|CHECK\|parser-noscript-done\|ok=1',start)
 assert 'NHTTPS|CHECK|parser-noscript-dom|ok=1' in output()[start:]
 assert 'parser-noscript-executed' not in output()[start:]
 result['parser']['normal-scripting-mode']=True
 result['checks'].append('Active native browser uses normal scripting mode: noscript markup stays inert raw text')
 for label,path,reason in (
  ('customized','/parser-customized.html','Customized built-in elements are not supported yet'),
  ('svg','/unsupported-svg.html','This HTML feature is not supported yet'),
  ('nodes','/node-limit.html','HTML exceeds the native page limit')):
  start=load(path);assert 'SITE|PAGE-ERROR|reason='+reason in output()[start:]
  image=stage/f'boot-{boot}-parser-recover-{label}.ppm';q.send('screendump',{'filename':str(image)});raw=image.read_bytes();assert re.match(rb'P6\s+1600\s+1000\s+255\s',raw)
  result['scanout_sha256']['parser-recover-'+label]=hashlib.sha256(raw).hexdigest();subprocess.run(['magick',str(image),str(image.with_suffix('.png'))],check=True,timeout=20)
  load('/parser-lines.html');result['parser']['recover-'+label]=True
 result['checks'].append('Unsupported customized elements, SVG and node exhaustion recover to a valid next page')
 start=load('resource://ladybird-demo/first-page');keys(['f8']);wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
 result['parser']['retired-realms']=True;result['passed']=True;return result
