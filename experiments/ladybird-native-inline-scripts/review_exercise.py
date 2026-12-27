# SPDX-License-Identifier: BSD-2-Clause
"""Real regressions for final-review findings; baseline observations survive fault."""
import hashlib,json,re,subprocess,time
from input_keys import keys_for_character
from frame_sync import frame_pattern
def exercise(q,trace,stage,boot):
 result=dict(passed=False,development=True,checks=[],scanout_sha256={},inline_review={})
 def save():(stage/'review-observations.json').write_text(json.dumps(result,indent=2)+'\n')
 def text():return trace.read_text(errors='replace') if trace.exists() else ''
 def output():
  value=text()
  assert not any(x in value for x in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','LIBWEB|DENY|','SCRIPT|UNHANDLED-EXCEPTION')),value[-3500:]
  return value
 def wait(pattern,start=0):
  end=time.monotonic()+55
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return start+m.end()
   time.sleep(.04)
  raise TimeoutError(pattern+': '+output()[-2500:])
 def keys(names):q.send('input-send-event',{'events':[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}} for down,items in ((True,names),(False,names[::-1])) for name in items]})
 origin='https://10.0.2.2:'+str(json.loads((stage/'fixture.json').read_text())['good_port'])
 def load(path):
  start=len(output());keys(['ctrl','l']);cursor=wait(frame_pattern(),wait(r'BROWSER\|ADDRESS-FOCUS',start))
  url=path if '://' in path else origin+path
  for char in url:
   names=keys_for_character(char);keys(names)
   for _ in names:cursor=wait(frame_pattern().replace(r'PAINT\|FRAME\|',r'PAINT\|FRAME\|phase=100\|'),cursor)
  keys(['ret']);end=wait(r'HISTORY\|SETTLED[^\r\n]*\n',start);wait(frame_pattern(),end);return start
 def snapshot(label):
  path=stage/f'boot-{boot}-{label}.ppm';q.send('screendump',{'filename':str(path)});raw=path.read_bytes();head=re.match(rb'P6\s+1600\s+1000\s+255\s',raw);assert head
  result['scanout_sha256'][label]=hashlib.sha256(raw).hexdigest();subprocess.run(['magick',str(path),str(path.with_suffix('.png'))],check=True,timeout=20);return raw[head.end():]
 save();wait(r'BROWSER\|READY\|interactive-local-forms');wait(r'HISTORY\|SETTLED[^\r\n]*\n')
 try:
  for suffix in ('','-exhausted'):
   start=load('/inline-review-bounds'+suffix+'.html');segment=output()[start:]
   sizes=list(map(int,re.findall(r'INLINE\|PREPARATION\|units=(\d+)',segment)))
   assert 'SITE|PAGE-ERROR|' in segment
   result['inline_review']['bounded-copy'+suffix]=bool(sizes) and max(sizes)<=16384
   result.setdefault('prepared_units',{})[suffix or 'ordinary']=sizes;snapshot('inline-review-bounds'+suffix);save()
  start=load('/inline-review-parser16.html');pixels=snapshot('inline-review-parser16');ink=sum(pixels[i:i+3]==bytes.fromhex('af31c0') for i in range(0,len(pixels),3))
  result['parser_tail_pixels']=ink;result['inline_review']['parser16-tail']=ink>100 and 'SITE|PAGE-ERROR|' not in output()[start:];save()
  start=load('/inline-review-parser17.html');result['inline_review']['parser17-budget']='SITE|PAGE-ERROR|reason=Too many inline scripts in this document' in output()[start:] and 'inline-seventeenth-ran' not in output()[start:];save()
  start=load('/inline-review-mixed.html');wait(r'NHTTPS\|CHECK\|inline-review-mixed-quotas\|ok=1',start);result['inline_review']['mixed-quotas']=True;save()
  start=load('/inline-review-unicode-nodes.html');result['inline_review']['unicode-direct-text']=all('NHTTPS|CHECK|inline-review-'+name+'|ok=1' in output()[start:] for name in ('cross-node-unicode','direct-text-only'));save()
  start=load('/inline-review-identity.html');segment=output()[start:]
  result['inline_review']['expected-record-identity']=all('NHTTPS|CHECK|inline-review-'+name+'|ok=1' in segment for name in ('distinct-records','reject-other-record','return-record'));save()
  start=load('/inline-review-filter.html');result['inline_review']['error-filter']='NHTTPS|CHECK|inline-review-unexpected-not-canceled|ok=1' in output()[start:];save()
  cursor=len(output());keys(['alt','f4']);wait(r'INLINE\|PARSE-NAVIGATION-PROBE\|armed',cursor)
  start=load('/inline-review-parse-nav.html');wait(r'INLINE\|PARSE-NAVIGATION-PROBE\|installed-before-parser',start);wait(r'INLINE\|CHECK\|error-navigation-restored-old-currentScript-and-released-probe',start)
  parser_transition=output()[start:]
  assert 'PARSER|RETIRED-BEFORE-NEXT-TOKEN' in parser_transition
  assert 'PARSER|UPSTREAM|detached|retired=1' in parser_transition
  assert 'HISTORY|COMMIT|' in output()[start:] and 'url=resource://ladybird-demo/first-page' in output()[start:]
  result['inline_review']['parser-active-navigation']=True;snapshot('inline-review-parser-navigation');save()
  cursor=len(output());keys(['f8']);wait(r'WINDOW\|CHECK\|retired-realms-collected',cursor);wait(r'SCRIPT\|CHECK\|retired-sessions-collected',cursor);result['inline_review']['review-realm-cleanup']=True;save()
  result['passed']=all(result['inline_review'].values());assert result['passed'],result['inline_review']
  result['checks'].append('Review regressions: bounded preparation, exact parser limit, expected identity, filtered errors and parser-active navigation')
  return result
 finally:save()
