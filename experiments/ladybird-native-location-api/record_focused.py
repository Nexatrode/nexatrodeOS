# SPDX-License-Identifier: BSD-2-Clause
"""Record only the focused Location acceptance, without claiming full regression."""
import json,re
from prepare import ROOT,HERE,STAGE,sha

REQUIRED={
 'location-components','location-denied','location-bounds','location-assign',
 'location-href','location-replace','location-reload',
}

def main():
 build=json.loads((STAGE/'build.json').read_text())
 validation=json.loads((STAGE/'validation.json').read_text())
 host=json.loads((STAGE/'host-verification.json').read_text())
 assert validation['passed']
 assert len(validation['boots'])==2
 assert host['passed'] is True and host['total']==152
 for group in ('inputs','port_sources'):
  for path,digest in build[group].items():assert sha(path)==digest,path
 for name,digest in build['artifacts'].items():assert sha(STAGE/name)==digest,name
 runs=[]
 for number,boot in enumerate(validation['boots'],1):
  assert boot['passed'] and boot.get('development') is True
  assert set(boot['fragments'])==REQUIRED and all(boot['fragments'].values())
  assert len(boot['checks'])==2
  assert 'fragment-location-api' in boot['scanout_sha256'] and 'fragment-location-reload' in boot['scanout_sha256']
  text=(STAGE/f'boot-{number}.log').read_text()
  for marker in ('NHTTPS|CHECK|location-components|ok=1','NHTTPS|CHECK|location-denied|ok=1','NHTTPS|CHECK|location-bounds|ok=1','NHTTPS|CHECK|location-assign|ok=1','NHTTPS|CHECK|location-href|ok=1','NHTTPS|CHECK|location-replace|ok=1','NHTTPS|CHECK|location-reload-request|ok=1'):
   assert marker in text,marker
  assert not re.search(r'NHTTPS\|CHECK\|[^\r\n]*\|ok=0',text)
  for label,digest in boot['scanout_sha256'].items():
   if label not in ('fragment-location-api','fragment-location-reload'):continue
   ppm=STAGE/f'boot-{number}-{label}.ppm'
   raw=ppm.read_bytes();head=re.match(rb'P6\s+1600\s+1000\s+255\s',raw)
   assert head and len(raw)==head.end()+1600*1000*3 and sha(ppm)==digest
   assert ppm.with_suffix('.png').is_file()
  runs.append(dict(boot=number,interaction_groups=len(boot['checks']),location_checks=boot['fragments'],scanout_sha256={k:v for k,v in boot['scanout_sha256'].items() if k in ('fragment-location-api','fragment-location-reload')},log_sha256=sha(STAGE/f'boot-{number}.log'),process_cleanup=validation['process_cleanup'][number-1]))
 requests=[json.loads(row)['path'] for row in (STAGE/'requests.jsonl').read_text().splitlines() if row]
 assert requests.count('/location-target.html?via=replace')==4
 result=dict(scope=build['scope'],passed=True,verification_kind='focused-only',full_inherited_regression_passed=False,focused_utm_cold_boots=2,host_checks=host['total'],location_cases=sorted(REQUIRED),same_origin_boundary=True,denied_navigation_is_atomic=True,reload_refetches_without_adding_history_entry=True,request_log_sha256=sha(STAGE/'requests.jsonl'),boots=runs,saved_data_used=False,storage=False,regular_vm_touched=False,pixel_wifi_touched=False,disposable_fixture_deleted=validation['disposable_fixture_deleted'],build_manifest_sha256=sha(STAGE/'build.json'),compile_fingerprints_sha256=sha(STAGE/'compile-fingerprints.json'),validation_sha256=sha(STAGE/'validation.json'),port_sources=build['port_sources'],artifacts=build['artifacts'],full_regression_failure='The full inherited run stopped before Location cases in the existing offscreen id-less input typing case: expected NHTTPS|VALUE|Adax, observed NHTTPS|VALUE|xAda after tab focus. This remains unresolved and is not reported as a passing full regression.',prerequisite_verification_sha256=sha(ROOT/'docs/ladybird-native-fragments-verification.json'))
 (ROOT/'docs/ladybird-native-location-api-focused-verification.json').write_text(json.dumps(result,indent=2)+'\n')
 print('PASS focused Location evidence recorded; inherited full regression is explicitly marked incomplete')

if __name__=='__main__':main()
