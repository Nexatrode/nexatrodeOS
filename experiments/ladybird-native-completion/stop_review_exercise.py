# SPDX-License-Identifier: BSD-2-Clause
"""Positive native gates for the two accepted final-review findings."""
import json,re
import gates
from driver import Driver
from frame_sync import frame_pattern

def run(q,trace,stage,boot,result):
 d=Driver(q,trace,stage,boot,result)
 origin='https://10.0.2.2:'+str(json.loads((stage/'fixture.json').read_text())['good_port'])
 stopped=origin+'/completion-stop-interactive.html';core=origin+'/completion-core.html'
 def passed(key):
  result['completion'][key]=True
  (stage/f'boot-{boot}-completion-observations.json').write_text(json.dumps(result,indent=2)+'\n')
 def done(label,start):end=d.ccheck(label,start);d.wait(frame_pattern(),end)
 def commit(start,url,kind):
  rows=re.findall(r'HISTORY\|COMMIT\|kind=(\w+)\|index=(\d+)\|count=(\d+)\|[^\r\n]*\|url=([^\r\n]+)',d.output()[start:])
  assert len(rows)==1 and rows[0][0]==kind and rows[0][3]==url,rows
  return int(rows[0][1]),int(rows[0][2])
 start=d.load(core);done('probe-done',start)
 start=d.address(stopped);done('callback-done',start);identity=commit(start,stopped,'push');passed('stop-history-identity')
 cursor=len(d.output());d.keys(['ctrl','r']);done('callback-done',cursor)
 assert commit(cursor,stopped,'replace')==identity
 d.csnapshot('review-history-reloaded');passed('stop-history-reload')
 cursor=len(d.output());d.keys(['alt','left']);d.settled(cursor);done('probe-done',cursor)
 back=commit(cursor,core,'traverse');assert back[0]==identity[0]-1 and back[1]==identity[1]
 d.csnapshot('review-history-back')
 cursor=len(d.output());d.keys(['alt','right']);done('callback-done',cursor)
 assert commit(cursor,stopped,'traverse')==identity
 d.csnapshot('review-history-forward');passed('stop-history-back-forward')
 result['checks'].append('Interactive Stop commits one displayed-page identity; Reload replaces it and Back/Forward traverse the correct entries')
 try:
  for kind in ('body','load','error'):
   path='/completion-ordered-'+kind+'.js';gates.arm(path);start=d.address('/completion-ordered-'+kind+'.html')
   d.ccheck('ordered-created',start);gates.wait_entered(path);d.cgc();d.csnapshot('ordered-'+kind+'-pending')
   gates.release(path);done('ordered-done',start);d.ccheck('ordered-state',start)
   if kind!='error':d.ccheck('ordered-body-entered',start);d.ccheck('ordered-body-returned',start)
   if kind=='load':d.ccheck('ordered-element-load',start)
   if kind=='error':d.ccheck('ordered-element-error',start)
   segment=d.output()[start:]
   assert segment.count('NHTTPS|CHECK|completion-ordered-window-load|ok=1')==1
   assert segment.count('COMPLETE|ACTION|name=stop|parser=1|endstate=1')==1
   d.csnapshot('ordered-'+kind+'-complete');passed('ordered-stop-'+kind)
  result['checks'].append('Real dynamic async=false classics survive native Stop in body/load/error callbacks without popping a cleared ordered queue')
 finally:gates.release_all()
