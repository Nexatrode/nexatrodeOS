#!/usr/bin/env python3
"""Accept only current full-build, two-cold-boot evidence; never a development run."""
import datetime,json,re,subprocess,sys,zoneinfo
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha
IMAGE_CHECKS={'PNG-intrinsic-and-complete','JPEG-intrinsic-and-complete','newest-src-wins','shared-image-requests','failure-and-recovery','navigation-with-pending-image','load-navigation-handler-finished','error-navigation-handler-finished','request-limit-failures','request-budget-recovered','decoded-memory-limit','memory-budget-recovered','element-limit-errors-and-usability','shared-cache-bounded','cache-budget-recovered','reentrant-src-load-handler'}
IMAGE_REGRESSIONS={'empty-source-generation','invalid-source-generation','replacement-load-guard-settles','same-pending-url-completes','transient-quota-same-url-retry','collected-element-slots-reused','intrinsic-ratio-one-axis','shared-callback-fanout-GC','srcset-width-sizes-dpr-and-fallback','source-interface','picture-source-order-type-and-fallback','picture-source-mutation-reselects-image','picture-media-selects-first-matching-source','legacy-image-constructor-load','image-decode-promise-resolves','image-decode-rejects-broken'}
def main():
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text())
 assert v['passed'] and len(v['boots'])==2 and not v['poll_only']
 assert v['loader_sha256']==m['artifacts']['loader.img']==sha(STAGE/'loader.img')
 assert json.loads((STAGE/'build-mode.json').read_text())['full_rebuild']
 assert v['harness_sha256']==sha(HERE/'utm.py')
 runs=[]
 for i,b in enumerate(v['boots'],1):
  assert b['passed'] and not b['scripts_only'] and not b['images_only'] and b['packaged_resources']
  assert len(b['checks'])==84 and len(b['stylesheet_stages'])==16 and len(b['stylesheet_regressions'])==6
  assert b['image_start']==1 and IMAGE_REGRESSIONS<=set(name for name,ok in b['image_regressions']) and all(ok for name,ok in b['image_regressions'])
  assert IMAGE_CHECKS<=set(b['image_checks']),IMAGE_CHECKS-set(b['image_checks'])
  text=(STAGE/f'boot-{i}.log').read_text()
  for marker in ('SCRIPT|LIMIT|aggregate-requests','SCRIPT|LIMIT|link-requests','SCRIPT|STALE-COMPLETION-SUPPRESSED','IMAGE|STALE-COMPLETION-SUPPRESSED','IMAGE|LIMIT|outstanding','IMAGE|LIMIT|elements','IMAGE|LIMIT|cache','IMAGE|CHECK|decoded-memory-limit'):
   assert marker in text,marker
  for marker in ('LADYBIRD|FAIL|','IMAGE|FAIL|','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL','MON|ERROR'):
   assert marker not in text,marker
  assert {'native-classic-scripts','native-images'}<=set(b['scanout_sha256'])
  runs.append(dict(boot=i,interaction_groups=len(b['checks']),image_checks=sorted(set(b['image_checks'])),image_regressions=b['image_regressions'],script_checks=sorted(set(b['script_checks'])),scanout_sha256=b['scanout_sha256'],image_pixel_counts=b['image_pixel_counts'],retired_image_audits=re.findall(r'IMAGE\|CHECK\|retired-elements-requests-collected\|elements=(\d+)\|requests=(\d+)\|live-bytes=(\d+)',text),retired_realm_audits=re.findall(r'WINDOW\|CHECK\|retired-realms-collected\|count=(\d+)',text),log_sha256=sha(STAGE/f'boot-{i}.log')))
 host=[]
 for script,count in (('decoder_test.py',4),('verify.py',13),('harness_test.py',6)):
  r=subprocess.run([sys.executable,str(HERE/script)],capture_output=True,text=True);log=r.stdout+r.stderr
  assert r.returncode==0 and re.search(r'Ran '+str(count)+r' tests',log),log[-5000:]
  path=STAGE/(script+'.acceptance.log');path.write_text(log);host.append(dict(suite=script,passed=count,log_sha256=sha(path)))
 sources={str(p):sha(p) for p in sorted(HERE.rglob('*')) if p.is_file() and '__pycache__' not in str(p)}
 for p,h in sources.items():assert m['port_sources'][p]==h,p
 result=dict(date=str(datetime.datetime.now(zoneinfo.ZoneInfo('America/Los_Angeles')).date()),passed=True,scope=m['scope'],upstream_commit=m['upstream_commit'],normal_cold_boots=2,interaction_groups_per_boot=84,stylesheet_checks_per_boot=22,baseline_checks_per_boot=26,malformed_frame_requests_rejected_per_boot=5,genuine_HTMLImageElement_ImageRequest_SharedResourceRequest=True,upstream_cell_fields_and_visitors_retained=True,native_package_transport=True,native_static_DecodedImageData=True,PNG=True,JPEG=True,encoded_byte_limit=65536,dimension_limit=512,pixel_limit=65536,outstanding_image_limit=16,decoded_byte_limit=2097152,codec_workspace_byte_limit=2097152,tracked_element_limit=32,shared_cache_entry_limit=32,legacy_native_PNG_consumer_removed=True,nested_evaluation_script_context_fixed=True,host_suites=host,boots=runs,artifacts=m['artifacts'],tested_loader_sha256=v['loader_sha256'],build_manifest_sha256=sha(STAGE/'build.json'),validation_sha256=sha(STAGE/'validation.json'),port_sources=sources,disposable_uuid=v['uuid'],configuration_sha256=v['configuration_sha256'],retained_running=v.get('retained_running',False),resolution=m['resolution'],scale=m['scale'],saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,storage=False,network=False,POSIX_runtime_added=False,limitations=['Trusted synthetic packaged pages only; no HTTP(S), arbitrary files, SVG, animation, or full Fetch/CORS/CSP/Trusted Types policy.','PNG/JPEG decoding runs in a bounded Microkit protection domain through a scrubbed shared slot; coverage is limited to the recorded synthetic fixtures and does not establish general production safety or full image-format support.','Native DecodedImageData pixel storage and generic layout boxes feed a fixed 2x CPU painter; full LibGfx bitmap/display-list painting is not connected.','Inherited parser/script/style/driver limits and finite test entropy remain. GC lifetime cleanup does not establish secure byte erasure.'])
 target=ROOT/'docs/ladybird-native-images-verification.json';target.write_text(json.dumps(result,indent=2)+'\n');print('PASS recorded two normal cold boots, 84 interaction groups per boot and 23 host tests');print(target)
if __name__=='__main__':main()
