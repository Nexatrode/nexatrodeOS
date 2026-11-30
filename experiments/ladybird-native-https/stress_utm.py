# SPDX-License-Identifier: BSD-2-Clause
"""Forty genuine image-source/GC cycles in an owned disposable UTM fixture."""
import sys,time,re,json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'experiments/ladybird-native-https'));import utm

def stress(q,trace,stage,boot,*args):
 def output():return trace.read_text(errors='replace') if trace.exists() else ''
 def wait(pattern,start=0):
  end=time.monotonic()+30
  while time.monotonic()<end:
   m=re.search(pattern,output()[start:])
   if m:return m
   time.sleep(.03)
  raise TimeoutError(pattern)
 def key(n):q.send('input-send-event',{'events':[{'type':'key','data':{'down':v,'key':{'type':'qcode','data':n}}} for v in (True,False)]})
 def select():q.send('input-send-event',{'events':[{'type':'key','data':{'down':v,'key':{'type':'qcode','data':n}}} for v,ns in ((True,('shift','f11')),(False,('f11','shift'))) for n in ns]})
 wait(r'RES\|READY');wait(r'SCRIPT\|DOCUMENT-COMPLETE');observations=[]
 for i in range(40):
  n=len(output());select();wait(r'IMAGE\|TRIAL-SELECTED\|14',n);key('f10');m=wait(r'IMAGE\|REGRESSION\|replacement-load-guard-settles\|ok=([01])',n)
  detail=re.findall(r'IMAGE\|DETAIL\|([^\n]+)',output()[n:]);observations.append(dict(iteration=i+1,ok=m[1]=='1',detail=detail));print(observations[-1],flush=True)
  assert m[1]=='1',observations[-1]
  key('f8');wait(r'WINDOW\|CHECK\|retired-realms-collected',n)
 assert len(observations)==40 and all(v['ok'] for v in observations)
 manifest=json.loads((stage/'build.json').read_text());record=dict(passed=True,iterations=40,loader_sha256=manifest['artifacts']['loader.img'],harness_sha256=utm.sha(Path(__file__)),observations=observations)
 (stage/'image-stress.json').write_text(json.dumps(record,indent=2)+'\n');return dict(passed=True,development=True,observations=observations)
utm.exercise=stress;utm.main()
