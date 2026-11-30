# SPDX-License-Identifier: BSD-2-Clause
import json,re,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,SELECTION_SOURCE,validate_base,sha
from fingerprint import validate as validate_compile
from acceptance import require_evidence
from runtime_utm import require_runtime
def main():
 validate_base();validate_compile(HERE,STAGE)
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text());h=json.loads((STAGE/'host-verification.json').read_text())
 for group in ('inputs','port_sources','licenses'):
  for path,digest in m[group].items():assert sha(Path(path))==digest,path
 for path,digest in m['artifacts'].items():assert sha(STAGE/path)==digest,path
 require_runtime(v,STAGE)
 assert v['poll_only'] is False and v['harness_sha256']==sha(HERE/'runtime_utm.py')
 assert v['loader_sha256']==sha(STAGE/'loader.img')==m['artifacts']['loader.img']
 assert all(v[k] is False for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 from verify import HOST_SUITES
 expected=[dict(path=str(p),count=n,source_sha256=sha(p)) for p,n in HOST_SUITES]
 expected.append(dict(path=str(SELECTION_SOURCE/'unicode/Cargo.toml'),count=8,source_sha256=sha(SELECTION_SOURCE/'unicode/lib.rs')))
 assert h['passed'] is True and h['total']==111 and h['suites']==expected
 runs=[]
 for i,boot in enumerate(v['boots'],1):
  require_evidence(boot);text=(STAGE/f'boot-{i}.log').read_text()
  assert not re.search(r'NHTTPS\|CHECK\|parser-[^\r\n]*\|ok=0',text)
  for marker in ('PARSER|CHECK|headless-inert-link','NHTTPS|VALUE|native parser line:14','PARSER|UPSTREAM|attached','PARSER|UPSTREAM|detached|retired=1','INLINE|PARSE|retired-before-next-token','WINDOW|CHECK|retired-realms-collected'):
   assert marker in text,marker
  for label,digest in boot['scanout_sha256'].items():assert sha(STAGE/f'boot-{i}-{label}.ppm')==digest,label
  runs.append(dict(boot=i,interaction_groups=len(boot['checks']),parser=boot['parser'],history=boot['history'],focus=boot['focus'],inline_scripts=boot['inline_scripts'],inline_review=boot['inline_review'],scanout_sha256=boot['scanout_sha256'],log_sha256=sha(STAGE/f'boot-{i}.log')))
 assert subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/'libweb_probe.elf')],text=True).strip()=='w _user_strerror'
 predecessor=json.loads((ROOT/'docs/ladybird-native-inline-scripts-verification.json').read_text())
 limitations=[s for s in predecessor['limitations'] if not s.startswith('Native parser handoff')]
 limitations += ['Actual upstream HTMLParser/HTMLTokenizer controller with native admission and retirement hooks; optional speculative prefetch disabled.','NativeScripts still coordinates document completion; full HTMLParserEndState, asynchronous parser-blocking external scripts, document.write and fragment controller integration are not ported in this milestone.','Active native Windows use Normal parser scripting mode. Headless callers retain the explicit legacy scripting argument.']
 result=dict(scope=m['scope'],passed=True,upstream_commit=m['upstream_commit'],native_upstream_parser=True,native_upstream_tokenizer=True,normal_cold_boots=2,host_checks=111,host_suites=h['suites'],owned_compilation_units=['HTMLParser','HTMLTokenizer','FFIHelpers','Microtask','ParserBoundary','Document','ParserProbe'],resolution=m['resolution'],scale=m['scale'],network=True,certificate_verification=True,saved_data_used=False,storage=False,regular_vm_touched=False,pixel_wifi_touched=False,boots=runs,artifacts=m['artifacts'],port_sources=m['port_sources'],build_manifest_sha256=sha(STAGE/'build.json'),compile_fingerprints_sha256=sha(STAGE/'compile-fingerprints.json'),validation_sha256=sha(STAGE/'validation.json'),fixture_uuid=v['uuid'],fixture_bundle=v['bundle'],disposable_fixture_deleted=True,configuration_sha256=v['configuration_sha256'],runtime_identity=v['runtime_identity'],runtime_version=v['runtime_version'],process_cleanup=v['process_cleanup'],runtime_commands_sha256={f'runtime-command-{i}.json':sha(STAGE/f'runtime-command-{i}.json') for i in (1,2)},prerequisite_verification_sha256=sha(ROOT/'docs/ladybird-native-inline-scripts-verification.json'),limitations=limitations)
 (ROOT/'docs/ladybird-native-parser-verification.json').write_text(json.dumps(result,indent=2)+'\n')
 print('PASS upstream native parser, exact source lines and two complete source-bound cold boots')
if __name__=='__main__':main()
