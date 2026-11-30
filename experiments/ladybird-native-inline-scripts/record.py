# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,json,re,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,GLOBALS_SOURCE,SELECTION_SOURCE,validate_base,sha
from fingerprint import validate as validate_compile
from acceptance import require_evidence
from runtime_utm import require_runtime
def main():
 validate_base();validate_compile(HERE,STAGE)
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text());h=json.loads((STAGE/'host-verification.json').read_text())
 for group in ('inputs','port_sources','licenses'):
  for p,d in m[group].items():assert sha(Path(p))==d,p
 for p,d in m['artifacts'].items():assert sha(STAGE/p)==d,p
 require_runtime(v,STAGE)
 assert v['poll_only'] is False and v['harness_sha256']==sha(HERE/'runtime_utm.py') and v['loader_sha256']==sha(STAGE/'loader.img')==m['artifacts']['loader.img']
 assert all(v[k] is False for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 from verify import HOST_SUITES
 expected=[dict(path=str(p),count=n,source_sha256=sha(p)) for p,n in HOST_SUITES]
 expected.append(dict(path=str(SELECTION_SOURCE/'unicode/Cargo.toml'),count=8,source_sha256=sha(SELECTION_SOURCE/'unicode/lib.rs')))
 assert h['passed'] is True and h['total']==105 and h['suites']==expected
 runs=[]
 for i,b in enumerate(v['boots'],1):
  require_evidence(b);text=(STAGE/f'boot-{i}.log').read_text()
  assert not re.search(r'NHTTPS\|CHECK\|inline-[^\r\n]*\|ok=0',text)
  for marker in ('NHTTPS|CHECK|inline-named-timer|ok=1','NHTTPS|CHECK|inline-external-named-timer|ok=1','INLINE|CHECK|error-navigation-restored-old-currentScript-and-released-probe','WINDOW|CHECK|retired-realms-collected'):
   assert marker in text,marker
  for label,digest in b['scanout_sha256'].items():assert sha(STAGE/f'boot-{i}-{label}.ppm')==digest,label
  runs.append(dict(boot=i,interaction_groups=len(b['checks']),inline_scripts=b['inline_scripts'],inline_review=b['inline_review'],parser_tail_pixels=b['parser_tail_pixels'],prepared_units=b['prepared_units'],scanout_sha256=b['scanout_sha256'],log_sha256=sha(STAGE/f'boot-{i}.log')))
 assert subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/'libweb_probe.elf')],text=True).strip()=='w _user_strerror'
 predecessor=json.loads((ROOT/'docs/ladybird-native-globals-verification.json').read_text())
 result=dict(predecessor,scope=m['scope'],owned_compilation_units=['ParserBridge','HTMLScriptElement','Scripts','ClassicScript','painter'],normal_cold_boots=2,boots=runs,artifacts=m['artifacts'],port_sources=m['port_sources'],build_manifest_sha256=sha(STAGE/'build.json'),compile_fingerprints_sha256=sha(STAGE/'compile-fingerprints.json'),validation_sha256=sha(STAGE/'validation.json'),fixture_uuid=v['uuid'],fixture_bundle=v['bundle'],configuration_sha256=v['configuration_sha256'],runtime_identity=v['runtime_identity'],runtime_version=v['runtime_version'],process_cleanup=v['process_cleanup'],runtime_commands_sha256={f'runtime-command-{i}.json':sha(STAGE/f'runtime-command-{i}.json') for i in (1,2)},prerequisite_verification_sha256=sha(ROOT/'docs/ladybird-native-globals-verification.json'))
 result['limitations']=[s for s in predecessor['limitations'] if not s.startswith('The existing explicit inline parser driver remains')]
 result['limitations'] += ['Native parser handoff and inline admission profile; no complete upstream HTMLParser/stylesheet-blocking semantics, document.write, modules, CSP or Trusted Types service.','Inline classics are bounded to16 admissions per document and16384 UTF8 source bytes; external script budgets remain separate. Parser yield ceiling follows the existing512-node document limit.','Bounded preparation collects at most16384 UTF16 units before the exact UTF8 byte check; temporary conversion allocation is bounded, not a general JavaScript heap quota.','Script-record expected-pointer predicates and synchronous navigation are native fixture utilities, not standard browser APIs.']
 (ROOT/'docs/ladybird-native-inline-scripts-verification.json').write_text(json.dumps(result,indent=2)+'\n')
 print('PASS real native inline classics, record identity and two complete source-bound cold boots')
if __name__=='__main__':main()
