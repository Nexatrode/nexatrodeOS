# SPDX-License-Identifier: BSD-2-Clause
import json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,PARENT,BASE,STAGE,validate_base
import sys
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import manifest_tool
import fingerprint
CLANG=str(manifest_tool(BASE/'build.json','clang++'))
def main():
 validate_base()
 inputs=[BASE/'build.json',BASE/'painter.command.json',BASE/'HTTPS.command.json',STAGE/'fixture.json',STAGE/'test-fixture-tls/ca.der']
 before=fingerprint.begin(HERE,STAGE,inputs)
 # Reuse the shared candidate-aware UI and navigation objects. The older
 # experiment-local painter predates the current geometry, resource-audit and
 # form-POST providers; relinking it drops symbols required by the shared DOM.
 painter_command=json.loads((BASE/'painter.command.json').read_text())
 https_command=json.loads((BASE/'HTTPS.command.json').read_text())
 assert '-DLADYBIRD_NATIVE_HISTORY_API_CANDIDATE=1' in painter_command
 assert '-DLADYBIRD_SITE_UPSTREAM_HISTORY=1' in painter_command
 assert '-DLADYBIRD_SITE_UPSTREAM_HISTORY=1' in https_command
 link=json.loads((BASE/'link-command.json').read_text());link[0]=str(manifest_tool(BASE/'build.json','ld.lld'))
 link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
 (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
 with (STAGE/'link.log').open('w') as out:r=subprocess.run(link,stdout=out,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-6500:])
 from network import build_worker
 build_worker(STAGE)
 (STAGE/'build-mode.json').write_text(json.dumps(dict(owned_units=['history-probe-network-worker'],shared_candidate_units=['painter','HTTPS'],shared_candidate_units_reused=True,inherited_engine=True,base_manifest_sha256=__import__('prepare').sha(BASE/'build.json')))+'\n')
 validate_base()
 deps=[]
 outputs=[STAGE/name for name in ('libweb_probe.elf','https-worker.elf','link-command.json','build-mode.json')]
 fingerprint.finish(HERE,STAGE,before,deps,outputs)
 print('PASS native history candidate strict link with current shared UI/navigation objects')
if __name__=='__main__':main()
