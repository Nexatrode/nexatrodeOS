# SPDX-License-Identifier: BSD-2-Clause
"""One-time pre-fix RED observation, not a passing browser verification gate.

Requires --expect-pre-fix-fault. Healthy fixed builds intentionally fail this
diagnostic's RED assertions; normal runtime_utm.py is the positive gate.
"""
import json,sys
from prepare import STAGE
import runtime_utm as runtime
from driver import Driver
from frame_sync import frame_pattern
import gates

def exercise(q,trace,stage,boot):
 result=dict(passed=False,development=True,checks=[],scanout_sha256={});d=Driver(q,trace,stage,boot,result)
 observed=dict(development=True,history_red=False,ordered_fault_red=False)
 def save():(stage/'review-red-observations.json').write_text(json.dumps(observed,indent=2)+'\n')
 save();d.wait(r'BROWSER\|READY\|interactive-local-forms');d.settled(0)
 start=d.load('/completion-core.html');done=d.ccheck('probe-done',start);d.wait(frame_pattern(),done)
 start=d.address('/completion-stop-interactive.html');done=d.ccheck('callback-done',start);d.wait(frame_pattern(),done);d.csnapshot('review-history-stopped')
 cursor=len(d.output());d.keys(['alt','left']);end=d.wait(r'HISTORY\|COMMIT[^\r\n]*\n',cursor)
 import re
 actual=re.findall(r'HISTORY\|COMMIT[^\r\n]*\|url=([^\r\n]+)',d.output()[cursor:])[-1]
 observed.update(actual_back_url=actual,expected_back_path='/completion-core.html',history_red=actual=='resource://ladybird-demo/first-page');save()
 assert observed['history_red'],'history finding did not reproduce'
 d.settled(cursor);d.csnapshot('review-history-wrong-back')
 path='/completion-ordered-body.js';gates.arm(path)
 try:
  start=d.address('/completion-ordered-body.html');d.ccheck('ordered-created',start);gates.wait_entered(path);d.cgc();d.csnapshot('review-ordered-pending')
  gates.release(path)
  # Driver rejects the actual native failure before matching this pattern;
  # runtime main then captures the fault and performs its normal cleanup.
  d.wait(r'LADYBIRD\|FAIL\|',start,timeout=10)
  raise AssertionError('expected native ordered-queue fault was not observed')
 finally:gates.release_all()

def main():
 assert sys.argv[1:]==['--expect-pre-fix-fault'],'use only for an explicit pre-fix RED observation'
 sys.argv=[sys.argv[0],'--boots','1'];runtime.exercise=exercise
 try:runtime.main()
 except AssertionError:pass
 observed=json.loads((STAGE/'review-red-observations.json').read_text());v=json.loads((STAGE/'validation.json').read_text());text=(STAGE/'boot-1.log').read_text()
 observed['ordered_fault_red']=all(s in text for s in ('NHTTPS|CHECK|completion-ordered-body-entered|ok=1','COMPLETE|ACTION|name=stop|parser=1|endstate=1','NHTTPS|CHECK|completion-ordered-body-returned|ok=1','LADYBIRD|FAIL|VERIFY|'))
 observed.update(uuid=v['uuid'],process_cleanup=v['process_cleanup'],fixture_deleted=v.get('disposable_fixture_deleted'),loader_sha256=v['loader_sha256'])
 (STAGE/'review-red-observations.json').write_text(json.dumps(observed,indent=2)+'\n')
 assert observed['history_red'] and observed['ordered_fault_red'] and not v['passed'] and observed['fixture_deleted'],observed
 assert all(p['exit_code']==0 for p in v['process_cleanup'])
 print(json.dumps(observed,indent=2))
if __name__=='__main__':main()
