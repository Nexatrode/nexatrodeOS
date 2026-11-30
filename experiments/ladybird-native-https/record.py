#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Reject partial/development/stale evidence; record exact two-boot acceptance."""
import datetime,json,re,subprocess,sys,zoneinfo
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha
from contract import validate
MARKERS=('NHTTPS|CHECK|resources','NHTTPS|CHECK|click','NHTTPS|CHECK|typed','NHTTPS|CHECK|negative-resources','NHTTPS|CHECK|cancel-armed','NHTTPS|REDIRECT-DENIED','NHTTPS|HTTP-ERROR|status=404','NHTTPS|ERROR|code=9','NHTTPS|STOPPED','WINDOW|CHECK|retired-realms-collected')
def main():
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text())
 assert v['passed'] and len(v['boots'])==2 and not v['poll_only']
 assert json.loads((STAGE/'build-mode.json').read_text())['full_rebuild']
 assert v['harness_sha256']==sha(HERE/'utm.py') and v['loader_sha256']==sha(STAGE/'loader.img')==m['artifacts']['loader.img']
 validate((STAGE/'input.system').read_text())
 stress=json.loads((STAGE/'image-stress.json').read_text());assert stress['passed'] and stress['iterations']==len(stress['observations'])==40 and all(v['ok'] for v in stress['observations'])
 assert stress['loader_sha256']==m['artifacts']['loader.img'] and stress['harness_sha256']==sha(HERE/'stress_utm.py')
 for group in ('inputs','port_sources','licenses'):
  for p,h in m[group].items():assert sha(Path(p))==h,p
 for p,h in m['artifacts'].items():assert sha(STAGE/p)==h,p
 runs=[]
 for i,b in enumerate(v['boots'],1):
  assert b['passed'] and b['https'] and not b['development'] and b['packaged_resources'] and not b['scripts_only'] and not b['images_only']
  assert b['https_boundaries'] and all(b['https_boundaries'].values()) and b['stop_label_pixels']>5
  assert len(b['checks'])>=80 and len(b['image_regressions'])==8 and all(ok for _,ok in b['image_regressions'])
  assert len(b['stylesheet_stages'])==16 and len(b['stylesheet_regressions'])==6 and min(b['https_pixels'].values())>100
  t=(STAGE/f'boot-{i}.log').read_text()
  for marker in MARKERS:assert marker in t,marker
  for marker in ('VMFault','MON|ERROR','LADYBIRD|FAIL|','WINDOW|STALE-CALLBACK|FAIL','packaged-allowed','SCRIPT|OLD-DOCUMENT-EVAL'):assert marker not in t,marker
  runs.append(dict(boot=i,interaction_groups=len(b['checks']),https_pixels=b['https_pixels'],scanout_sha256=b['scanout_sha256'],log_sha256=sha(STAGE/f'boot-{i}.log')))
 suites=[]
 for path,count in ((HERE/'verify.py',8),(HERE/'harness_test.py',7),(ROOT/'experiments/ladybird-native-images/verify.py',12),(ROOT/'experiments/ladybird-native-images/decoder_test.py',4)):
  r=subprocess.run([sys.executable,str(path)],capture_output=True,text=True);log=r.stdout+r.stderr;assert r.returncode==0 and re.search(f'Ran {count} tests',log),log[-4000:];suites.append(dict(path=str(path),count=count))
 undefined=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/'libweb_probe.elf')],text=True);assert undefined.strip()=='w _user_strerror',undefined
 result=dict(stress=dict(iterations=40,passed=True,harness_sha256=stress['harness_sha256'],record_sha256=sha(STAGE/'image-stress.json')),scope=m['scope'],tested_at=datetime.datetime.now(zoneinfo.ZoneInfo('America/Los_Angeles')).isoformat(),passed=True,network=True,certificate_verification=True,fixture=m['fixture'],storage=False,saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,resolution=m['resolution'],scale=m['scale'],upstream_commit=m['upstream_commit'],boots=runs,host_suites=suites,artifacts=m['artifacts'],port_sources=m['port_sources'],inputs=m['inputs'],licenses=m['licenses'],limitations=['Controlled loopback origins only; fixture CA only in disposable build','No full Fetch/CORS/CSP, arbitrary Internet browsing or production browser security claim','Inherited trusted display/input MMIO spans adjacent VirtIO devices; RTC is mapped in isolated TLS worker','Fixed CPU painter and prior bounded PNG/JPEG codec; no full Ladybird display-list renderer'])
 # Keep the publication concise; full immutable build inputs live in the ignored manifest.
 result['input_count']=len(result.pop('inputs'));result['source_count']=len(result['port_sources'])
 (ROOT/'docs/ladybird-native-https-verification.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS current full-build two-cold-boot HTTPS verification record')
if __name__=='__main__':main()
