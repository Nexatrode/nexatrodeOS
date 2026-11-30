#!/usr/bin/env python3
"""Short genuine-input probe for link lifecycle regressions, using disposable UTM."""
import re,time,json
import utm
from mac_console import locked

def exercise(q,trace,stage,boot):
 def wait(pattern):
  deadline=time.monotonic()+60
  while time.monotonic()<deadline:
   assert not locked(),'Mac locked during link regression probe'
   text=trace.read_text(errors='replace') if trace.exists() else ''
   assert not any(t in text for t in ('LINK|REGRESSION-FAIL','VMFault','WINDOW|JOB-EXCEPTION','WINDOW|STALE-CALLBACK|FAIL')),text[-5000:]
   if re.search(pattern,text):return
   time.sleep(.08)
  raise TimeoutError(pattern)
 wait(r'RES\|READY\|styles=2')
 q.send('input-send-event',{'events':[{'type':'key','data':{'down':v,'key':{'type':'qcode','data':'f4'}}} for v in (True,False)]})
 wait(r'LINK\|CHECK\|rel-and-reentrant-load-error-regressions-passed')
 result=dict(passed=True,checks=['Real VirtIO key starts rel preservation and synchronous load/error replacement regressions'])
 (stage/f'boot-{boot}-regression-probe.json').write_text(json.dumps(result,indent=2)+'\n')
 return result
if __name__=='__main__':
 utm.exercise=exercise
 utm.main()
