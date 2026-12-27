# SPDX-License-Identifier: BSD-2-Clause
"""Native negative oracle on the immutable completion image; own outputs only."""
import sys,json,shutil,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/ladybird-native-completion'))
import runtime_utm as runtime
from driver import Driver
import fixture_server as server
BASE=ROOT/'build/ladybird-native-completion';STAGE=ROOT/'build/ladybird-native-fragments'
run=STAGE/('diagnostic-'+str(uuid.uuid4())[:8]);run.mkdir(parents=True)
m=json.loads((BASE/'build.json').read_text())
for name in set(m['artifacts'])|{'build.json','fixture.json','normal-report.txt'}:
 p=BASE/name
 if p.is_file():(run/name).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,run/name)
for name in ('test-fixture-tls','bad-cert'):shutil.copytree(BASE/name,run/name)
module=server
while hasattr(module,'parent'):module=module.parent
namespace=getattr(module.serving,"__wrapped__",module.serving).__globals__
original=namespace["routes"]
def routes(port=443):
 content=original(port)
 content['/fragment-red.html']=('text/html',b"<html><body><h1>Native fragment probe</h1><div id='gap' style='height:800px'></div><p id='target'>Target</p><script>__httpsCheck('fragment-location-present',typeof location==='object');</script></body></html>")
 return content
namespace["routes"]=routes
runtime.STAGE=run

def exercise(q,trace,stage,boot,*args):
 result=dict(passed=False,development=True,checks=[],scanout_sha256={});d=Driver(q,trace,stage,boot,result)
 d.wait(r'BROWSER\|READY\|interactive-local-forms');d.settled(0)
 start=d.load('/fragment-red.html');d.wait(r'NHTTPS\|CHECK\|fragment-location-present\|ok=0',start)
 start=d.address('/fragment-red.html#target');d.wait(r'SITE\|PAGE-ERROR\|reason=Fragment navigation is not supported',start)
 d.csnapshot('missing-native-fragments')
 (stage/'red-observations.json').write_text(json.dumps(dict(missing_location=True,fragment_rejected=True,loader_sha256=runtime.sha(BASE/'loader.img')),indent=2)+'\n')
 # Expected RED is an observation, never a candidate verification pass.
 result['observed_expected_red']=True;return dict(result,passed=True)
runtime.exercise=exercise
sys.argv=[sys.argv[0],'--boots','1'];runtime.main()
print('PASS observed predecessor missing Location and rejecting actual URL fragment; development-only evidence',run)
