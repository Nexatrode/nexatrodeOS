# SPDX-License-Identifier: BSD-2-Clause
"""Only current source-bound normal two-cold-boot evidence is publishable."""
import json,re,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,SELECTION_SOURCE,sha,validate_base
from fingerprint import validate as validate_compilation
from runtime_utm import require_runtime
from acceptance import require_evidence
from contract import validate
def main():
 validate_base();validate_compilation(HERE,STAGE)
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text());host=json.loads((STAGE/'host-verification.json').read_text())
 for group in ('inputs','port_sources','licenses'):
  for p,digest in m[group].items():assert sha(Path(p))==digest,p
 for p,digest in m['artifacts'].items():assert sha(STAGE/p)==digest,p
 assert v.get('passed') is True and v['poll_only'] is False and v['harness_sha256']==sha(HERE/'runtime_utm.py')
 assert v['loader_sha256']==m['artifacts']['loader.img']==sha(STAGE/'loader.img')
 assert all(v[k] is False for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 require_runtime(v,STAGE);validate((STAGE/'input.system').read_text())
 from verify import HOST_SUITES
 expected=[dict(path=str(path),count=count,source_sha256=sha(path)) for path,count in HOST_SUITES]
 expected.append(dict(path=str(SELECTION_SOURCE/'unicode/Cargo.toml'),count=8,source_sha256=sha(SELECTION_SOURCE/'unicode/lib.rs')))
 assert host['passed'] is True and host['suites']==expected and host['total']==17
 runs=[]
 for index,boot in enumerate(v['boots'],1):
  require_evidence(boot);text=(STAGE/f'boot-{index}.log').read_text()
  assert not re.search(r'NHTTPS\|CHECK\|globals-[^\r\n]*\|ok=0',text)
  for marker in ('WINDOW|CHECK|retired-realms-collected','HISTORY|COMMIT|kind=traverse','HISTORY|FOCUS-REVEAL','NHTTPS|CHECK|globals-error-recovery|ok=1','NHTTPS|CHECK|globals-errors-done|ok=1'):
   assert marker in text,marker
  from exercise import validate_script_errors
  validate_script_errors(text,complete=True)
  for name,digest in boot['scanout_sha256'].items():assert sha(STAGE/f'boot-{index}-{name}.ppm')==digest,name
  runs.append(dict(boot=index,interaction_groups=len(boot['checks']),globals=boot['globals'],globals_checks=boot['globals_checks'],scanout_sha256=boot['scanout_sha256'],log_sha256=sha(STAGE/f'boot-{index}.log')))
 undefined=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/'libweb_probe.elf')],text=True).strip();assert undefined=='w _user_strerror',undefined
 predecessor=json.loads((ROOT/'docs/ladybird-native-selection-verification.json').read_text())
 result=dict(passed=True,scope=m['scope'],upstream_commit=m['upstream_commit'],owned_compilation_units=['ParserBoundary'],inherited_verified_engine=True,host_test_count=17,host_suites=expected,normal_cold_boots=2,boots=runs,resolution=[1600,1000],scale=2,saved_data_used=False,storage=False,regular_vm_touched=False,pixel_wifi_touched=False,network=True,certificate_verification=True,artifacts=m['artifacts'],port_sources=m['port_sources'],build_manifest_sha256=sha(STAGE/'build.json'),compile_fingerprints_sha256=sha(STAGE/'compile-fingerprints.json'),validation_sha256=sha(STAGE/'validation.json'),runtime_only=True,utm_application_used=False,utm_registered=False,disposable_fixture_deleted=True,fixture_uuid=v['uuid'],fixture_bundle=v['bundle'],configuration_sha256=v['configuration_sha256'],runtime_identity=v['runtime_identity'],runtime_version=v['runtime_version'],process_cleanup=v['process_cleanup'],runtime_commands_sha256={f'runtime-command-{i}.json':sha(STAGE/f'runtime-command-{i}.json') for i in (1,2)},prerequisite_verification_sha256=sha(ROOT/'docs/ladybird-native-selection-verification.json'))
 result['limitations']=[s for s in predecessor['limitations'] if not s.startswith('Earlier development fixture named top-level function')]
 result['limitations'] += ['The existing explicit inline parser driver remains; this repairs host realm entry and actual ScriptOrModule attribution, not full HTMLScriptElement/ClassicScript inline currentScript lifecycle.','Navigation cleanup proves retired realm collection; not secure byte erasure.']
 (ROOT/'docs/ladybird-native-globals-verification.json').write_text(json.dumps(result,indent=2)+'\n')
 print('PASS native inline realm regression and complete two-normal-cold-boot evidence, source seals and exact cleanup')
if __name__=='__main__':main()
