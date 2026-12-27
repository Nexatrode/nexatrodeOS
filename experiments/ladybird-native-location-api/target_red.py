# SPDX-License-Identifier: BSD-2-Clause
"""Corrected target-focus fixture against the archived reviewed native image."""
import sys,json,shutil,uuid
from pathlib import Path
import runtime_utm as runtime
from prepare import HERE,STAGE
from driver import Driver
initial='--initial' in sys.argv
named='--named' in sys.argv
archive=STAGE/'review-native-red';run=STAGE/('target-red-'+str(uuid.uuid4())[:8]);run.mkdir()
m=json.loads((archive/'build.json').read_text())
for group in ('inputs','port_sources'):
 mapped={}
 for name,digest in m[group].items():
  p=Path(name)
  if group=='port_sources' and p.is_relative_to(HERE):p=archive/'source'/p.relative_to(HERE)
  elif group=='inputs' and p.is_relative_to(STAGE) and (archive/p.relative_to(STAGE)).is_file():p=archive/p.relative_to(STAGE)
  assert p.is_file() and runtime.sha(p)==digest,str(p)
  mapped[str(p)]=digest
 m[group]=mapped
for name in set(m['artifacts'])|{'fixture.json','normal-report.txt'}:
 p=archive/name
 if p.is_file():shutil.copy2(p,run/name)
for name in ('test-fixture-tls','bad-cert'):shutil.copytree(STAGE/name,run/name)
(run/'build.json').write_text(json.dumps(m,indent=2)+'\n')
runtime.STAGE=run

def exercise(q,trace,stage,boot,*args):
 result=dict(passed=False,development=True,checks=[],scanout_sha256={});d=Driver(q,trace,stage,boot,result)
 d.wait(r'BROWSER\|READY\|interactive-local-forms');d.settled(0)
 if named:
  page=d.load('/fragments-review-static.html#named-input');assert d.scroll()>1000,d.scroll();d.fsnapshot('corrected-named-anchor-red')
 elif initial:
  page=d.load('/fragments-review-initial.html#two');d.wait(r'HISTORY\|FOCUS-REVEAL\|[^\n]*scroll=[1-9][0-9]{2,}',page)
  assert d.scroll()==0,d.scroll();d.fsnapshot('corrected-parser-focus-red')
 else:
  page=d.load('/completion-fragments-review.html');at=d.fclick('review-focus',page)
  d.wait(r'NHTTPS\|CHECK\|review-sync-target\|ok=0',at);d.settled(at);d.fsnapshot('corrected-target-red')
 result.update(passed=True,observed_expected_red=True);return result
runtime.exercise=exercise
sys.argv=[sys.argv[0],'--boots','1'];runtime.main()
print('PASS actual corrected target-focus RED on archived12unit image',run)
