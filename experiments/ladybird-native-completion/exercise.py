# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,os,re,time
from prepare import BLOCKING_SOURCE
from driver import Driver
from frame_sync import frame_pattern
spec=importlib.util.spec_from_file_location('completion_blocking_exercise',BLOCKING_SOURCE/'exercise.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
INLINE_KEYS=parent.INLINE_KEYS;MIXED_KEYS=parent.MIXED_KEYS;ERROR_KEYS=parent.ERROR_KEYS
def exercise(q,trace,stage,boot,*args):
 phase=os.getenv('LADYBIRD_COMPLETION_FOCUSED');assert phase in (None,'core','waits','stop','reentrant-stop','navigation','review')
 assert os.getenv('LADYBIRD_BLOCKING_FOCUSED') is None
 result=dict(passed=False,development=True,checks=[],scanout_sha256={}) if phase else parent.exercise(q,trace,stage,boot,*args)
 result['passed']=False;result['completion']={};d=Driver(q,trace,stage,boot,result)
 d.wait(r'BROWSER\|READY\|interactive-local-forms');d.settled(0)
 start=d.load('/completion-core.html');done=d.ccheck('probe-done',start);d.wait(frame_pattern(),done)
 for name in ('dcl','load','event-identity','order','pageshow-observed','state','timing','constructor','clock'):
  d.ccheck(name,start);result['completion'][name]=True
 clock=re.search(r'NHTTPS\|CHECK\|completion-clock\|ok=1\s+NHTTPS\|VALUE\|(\d+)',d.output()[start:]);assert clock
 assert abs(int(clock[1])/1000-time.time())<10,'native RTC differs from real host UTC'
 assert 'COMPLETE|DONE|showing=1|loaded=1' in d.output()[start:]
 d.csnapshot('core');result['checks'].append('Real upstream readiness, queued DCL/load/pageshow, PageTransitionEvent identity, timing and parser detach')
 start=d.load('/no-completion-authority.html');d.ccheck('authority-absent',start)
 result['completion']['fixture-controls-scoped']=True;d.csnapshot('ordinary-authority')
 result['checks'].append('Ordinary HTTPS pages cannot access the completion fixture control or snapshot functions')
 if phase!='core':
  from gated_exercise import completion
  completion(q,trace,stage,boot,result,phase)
 start=d.load('resource://ladybird-demo/first-page');d.keys(['f8']);d.wait(r'WINDOW\|CHECK\|retired-realms-collected',start)
 result['completion']['retired-realms']=True;result['passed']=True;return result
