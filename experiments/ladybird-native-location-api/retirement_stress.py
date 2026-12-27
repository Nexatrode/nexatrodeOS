# SPDX-License-Identifier: BSD-2-Clause
"""Repeated actual hashchange navigation, Back refetch and retired-realm GC."""
import re,json,time,os,subprocess,shutil
from frame_sync import frame_pattern

def run(d,result):
 class DiagnosticDriver(type(d)):
  def wait(self,pattern,start=0,timeout=300):
   began=time.monotonic();soft=None
   while time.monotonic()-began<timeout:
    match=re.search(pattern,self.output()[start:])
    if match:
     if soft is not None:soft['completed_seconds']=time.monotonic()-began
     return start+match.end()
    if soft is None and time.monotonic()-began>=55:
     from runtime_utm import capture_failure
     children=subprocess.check_output(['ps','-axo','pid,ppid,comm'],text=True).splitlines()
     pids=[int(row.split(None,2)[0]) for row in children[1:] if len(row.split(None,2))==3 and row.split(None,2)[1]==str(os.getpid()) and 'QEMULauncher' in row]
     capture_failure(self.q,self.stage,self.boot,pids[0] if len(pids)==1 else None)
     stalls=result.setdefault('stress_soft_stalls',[]);soft=dict(pattern=pattern,seconds=time.monotonic()-began);stalls.append(soft)
     for suffix in ('json','ppm'):
      p=self.stage/f'boot-{self.boot}-failure.{suffix}'
      if p.exists():shutil.copy2(p,self.stage/f'boot-{self.boot}-stress-soft-{len(stalls)}.{suffix}')
     print('DIAGNOSTIC soft55s stall',pattern,flush=True)
    time.sleep(.04)
   raise TimeoutError('Diagnostic300s: '+pattern+': '+self.output()[-1500:])
 d=DiagnosticDriver(d.q,d.trace,d.stage,d.boot,result)
 page=d.load('/completion-fragments-retire.html')
 for cycle in range(192):
  at=len(d.output());d.keys(['home']);end=d.wait(r'BROWSER\|SCROLL\|y=0',at);d.wait(frame_pattern(),end)
  at=d.fclick('hash-retire',page);returned=d.fcheck('retire-returned',at);end=d.wait(r'BROWSER\|PAGE\|id=0',at);d.settled(max(returned,end))
  assert 'NHTTPS|CHECK|fragment-change|' not in d.output()[returned:]
  at=len(d.output());d.keys(['f8']);d.wait(r'WINDOW\|CHECK\|retired-realms-collected',at)
  at=len(d.output());d.keys(['alt','left']);d.settled(at);page=at
  assert 'NHTTPS|PAGE|' in d.output()[at:]
  (d.stage/f'boot-{d.boot}-retirement-stress.json').write_text(json.dumps(dict(cycles=cycle+1,native_navigation=True,real_gc=True),indent=2)+'\n')
  print('PASS retirement stress cycle',cycle+1,flush=True)
 result['checks'].append('192 actual hashchange replacements, Back refetches and retired realm collections')
