# SPDX-License-Identifier: BSD-2-Clause
"""Publish complete, source-bound native Location API verification."""
import json,re,subprocess
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,validate_base,sha,SELECTION_SOURCE
from acceptance import require_evidence,KEYS,SCANS
from runtime_utm import require_runtime
from fingerprint import validate as validate_compile
UNITS={'Location','painter','binding_Location','FragmentIntrinsic'}
def main():
 validate_base();validate_compile(HERE,STAGE)
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text());h=json.loads((STAGE/'host-verification.json').read_text())
 for group in ('inputs','port_sources','licenses'):
  for name,digest in m[group].items():assert sha(Path(name))==digest,name
 for name,digest in m['artifacts'].items():assert sha(STAGE/name)==digest,name
 require_runtime(v,STAGE)
 assert m.get('test_input_ack') is True
 assert v['harness_sha256']==sha(HERE/'runtime_utm.py') and v['loader_sha256']==m['artifacts']['loader.img']
 assert all(v[k] is False for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 from verify import HOST_SUITES
 expected=[dict(path=str(p),count=n,source_sha256=sha(p)) for p,n in HOST_SUITES]
 expected.append(dict(path=str(SELECTION_SOURCE/'unicode/Cargo.toml'),count=8,source_sha256=sha(SELECTION_SOURCE/'unicode/lib.rs')))
 assert h['passed'] is True and h['total']==154 and h['suites']==expected
 previous=json.loads((BASE/'validation.json').read_text());expected_scans=set(previous['boots'][0]['scanout_sha256'])|{'fragment-'+s for s in SCANS}
 runs=[]
 for number,boot in enumerate(v['boots'],1):
  require_evidence(boot);text=(STAGE/f'boot-{number}.log').read_text()
  assert re.search(r'INPUT\|ACK\|sequence=[1-9][0-9]{3,}',text)
  assert len(boot['checks'])>=128 and set(boot['scanout_sha256'])==expected_scans
  assert not re.search(r'NHTTPS\|CHECK\|[^\r\n]*\|ok=0',text)
  for marker in ('LADYBIRD|FAIL|','VMFault','MON|ERROR','LIBWEB|DENY|','SCRIPT|UNHANDLED-EXCEPTION','SCRIPT|OLD-DOCUMENT-EVAL','WINDOW|STALE-CALLBACK|FAIL'):assert marker not in text,marker
  for marker in ('FRAGMENT|NAVIGATED|','FRAGMENT|VIEWPORT|found=1','NHTTPS|CHECK|fragment-constructor|ok=1','NHTTPS|CHECK|fragment-event|ok=1','NHTTPS|CHECK|fragment-capacity-done|ok=1','NHTTPS|CHECK|fragment-retire-returned|ok=1','NHTTPS|CHECK|location-components|ok=1','NHTTPS|CHECK|location-denied|ok=1','NHTTPS|CHECK|location-bounds|ok=1','NHTTPS|CHECK|location-assign|ok=1','NHTTPS|CHECK|location-href|ok=1','NHTTPS|CHECK|location-replace|ok=1','NHTTPS|CHECK|location-reload-request|ok=1','WINDOW|CHECK|retired-realms-collected'):
   assert marker in text,marker
  for label,digest in boot['scanout_sha256'].items():
   p=STAGE/f'boot-{number}-{label}.ppm';raw=p.read_bytes();head=re.match(rb'P6\s+1600\s+1000\s+255\s',raw)
   assert head and len(raw)==head.end()+1600*1000*3 and sha(p)==digest,label
   assert p.with_suffix('.png').is_file()
  run=dict(boot);run.update(boot=number,interaction_groups=len(boot['checks']),log_sha256=sha(STAGE/f'boot-{number}.log'));runs.append(run)
 requests=[json.loads(row)['path'] for row in (STAGE/'requests.jsonl').read_text().splitlines() if row]
 assert requests.count('/location-target.html?via=replace')==2*len(v['boots'])
 assert '-DNATIVE_FRAGMENTS_TEST_INPUT_ACK' in json.loads((STAGE/'painter.command.json').read_text())
 assert subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/'libweb_probe.elf')],text=True).strip()=='w _user_strerror'
 predecessor=json.loads((ROOT/'docs/ladybird-native-fragments-verification.json').read_text())
 limitations=[]
 for value in predecessor['limitations']:
  if value.startswith('History holds32'):value='History holds32 URL/scroll/document-identity entries. Live same-document traversal preserves DOM/JS state; cross-document traversal reloads and does not restore form state.'
  value=value.replace('fragment navigation, ','').replace('fragments, ','')
  if value.startswith('Window.location exposes read-only href and hash only;'):
   value='The upstream same-origin Location interface is connected for URL components, href, assign, replace, and reload. Cross-origin/unsupported destinations are rejected before loader entry. Full Navigation API, nested contexts, scroll-into-view focus chains, and retained cross-document history remain unsupported.'
  limitations.append(value)
 limitations += ['Native platform history/viewport adaptation uses actual upstream Location/hash, HashChangeEvent, Document indicated-part and target selector semantics. It is not the full upstream Navigation API/traversable/session-history/paintable scroll stack.', 'Unsupported native URL capacity and non-same-origin destinations throw a genuine NotSupportedError before state mutation; no general JavaScript heap quota or production browser security is claimed.']
 limitations.append('A prior normal run reached the retirement case and timed out after55 seconds with its trace ending mid-console output; the cause remains unresolved. A subsequent192-cycle retirement/Back/GC stress run passed without any55-second soft stall. These functional checks do not establish production liveness under severe host contention.')
 result=dict(scope=m['scope'],passed=True,upstream_commit=m['upstream_commit'],native_test_input_ack=True,native_location=True,native_location_components=True,native_location_assign_replace_reload=True,native_hash_change_event=True,native_indicated_part=True,native_same_document_history=True,normal_cold_boots=2,host_checks=154,host_suites=h['suites'],owned_compilation_units=sorted(UNITS),resolution=m['resolution'],scale=m['scale'],network=True,certificate_verification=True,saved_data_used=False,storage=False,regular_vm_touched=False,pixel_wifi_touched=False,boots=runs,artifacts=m['artifacts'],port_sources=m['port_sources'],build_manifest_sha256=sha(STAGE/'build.json'),compile_fingerprints_sha256=sha(STAGE/'compile-fingerprints.json'),validation_sha256=sha(STAGE/'validation.json'),fixture_uuid=v['uuid'],fixture_bundle=v['bundle'],disposable_fixture_deleted=True,configuration_sha256=v['configuration_sha256'],runtime_identity=v['runtime_identity'],runtime_version=v['runtime_version'],process_cleanup=v['process_cleanup'],runtime_commands_sha256={f'runtime-command-{i}.json':sha(STAGE/f'runtime-command-{i}.json') for i in (1,2)},prerequisite_verification_sha256=sha(ROOT/'docs/ladybird-native-fragments-verification.json'),limitations=limitations)
 (ROOT/'docs/ladybird-native-location-api-verification.json').write_text(json.dumps(result,indent=2)+'\n')
 print('PASS native Location API and two complete source-bound cold boots')
if __name__=='__main__':main()
