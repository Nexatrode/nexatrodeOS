# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,json,re,subprocess,sys
from pathlib import Path
from prepare import ROOT,HERE,PARENT,HISTORY_SOURCE,INLINE_SOURCE,FLEX_SOURCE,BASE,STAGE,sha
from contract import validate
from acceptance import require_evidence
from fingerprint import validate as validate_compilation
from controls_profile import validate as validate_generated
from runtime_utm import require_runtime
spec=importlib.util.spec_from_file_location('history_parent_record',PARENT/'record.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
require_cleanup=parent.require_cleanup
record_result=parent.record_result

def require_configuration(v,stage):
 assert v.get('configuration_sha256')==sha(stage/'config-visible.plist'),'disposable configuration mismatch'

def main():
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text());require_cleanup(v);require_configuration(v,STAGE);validate_compilation(HERE,STAGE);validate_generated(STAGE)
 assert len(v['boots'])==2 and not v['poll_only']
 mode=json.loads((STAGE/'build-mode.json').read_text());assert not mode['development'] and mode['all_owned_units_rebuilt'] and mode['inherited_engine'] and mode['base_manifest_sha256']==sha(BASE/'build.json')
 harness=HERE/('runtime_utm.py' if v.get('runtime_only') else 'utm.py')
 assert v['harness_sha256']==sha(harness) and v['loader_sha256']==sha(STAGE/'loader.img')==m['artifacts']['loader.img']
 if v.get('runtime_only'):require_runtime(v,STAGE)
 validate((STAGE/'input.system').read_text())
 for group in ('inputs','port_sources','licenses'):
  for path,digest in m[group].items():assert sha(Path(path))==digest,path
 for path,digest in m['artifacts'].items():assert sha(STAGE/path)==digest,path
 runs=[]
 for index,boot in enumerate(v['boots'],1):
  require_evidence(boot)
  assert boot['inline_style'] and all(boot['inline_style'].values())
  assert boot['history'] and all(boot['history'].values()) and boot['focus'] and all(boot['focus'].values())
  text=(STAGE/f'boot-{index}.log').read_text()
  for marker in ('HISTORY|COMMIT|kind=traverse','HISTORY|FOCUS-REVEAL','WINDOW|CHECK|retired-realms-collected','NHTTPS|CHECK|resources|ok=1'):assert marker in text,marker
  assert not any(s in text for s in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL'))
  for name,digest in boot['scanout_sha256'].items():assert sha(STAGE/f'boot-{index}-{name}.ppm')==digest,name
  runs.append(dict(boot=index,interaction_groups=len(boot['checks']),inline_style=boot['inline_style'],controls=boot['controls'],raster_work=boot['raster_work'],flex=boot['flex'],history=boot['history'],focus=boot['focus'],scanout_sha256=boot['scanout_sha256'],log_sha256=sha(STAGE/f'boot-{index}.log')))
 suites=[]
 for path,count in ((HERE/'verify.py',17),(HERE/'profile_test.py',7),(HERE/'harness_test.py',11),(HERE/'acceptance_test.py',8),(HERE/'metrics_test.py',1),(HERE/'raster_test.py',1),(HERE/'runtime_test.py',7),(INLINE_SOURCE/'frame_sync_test.py',5),(HISTORY_SOURCE/'fingerprint_test.py',7)):
  r=subprocess.run([sys.executable,str(path)],capture_output=True,text=True);out=r.stdout+r.stderr;assert r.returncode==0 and re.search(f'Ran {count} tests?',out),out[-5000:];suites.append(dict(path=str(path),count=count))
 result=record_result(m,runs,suites);result.update(inherited_engine=True,owned_compilation_units=mode['owned_units'],configuration_sha256=v['configuration_sha256'],compile_fingerprints_sha256=sha(STAGE/'compile-fingerprints.json'))
 result.update(qmp_only=v["qmp_only"],disposable_fixture_deleted=True,generated_inputs_sha256=sha(STAGE/'generated-inputs.json'))
 result['runtime_only']=bool(v.get('runtime_only'))
 if result['runtime_only']:
  result.update(utm_application_used=False,runtime_identity=v['runtime_identity'],runtime_version=v['runtime_version'],process_cleanup=v['process_cleanup'],runtime_commands_sha256={f'runtime-command-{i}.json':sha(STAGE/f'runtime-command-{i}.json') for i in (1,2)})
  result['limitations'].append('The installed UTM QEMU runtime was launched directly with HVF and real VirtIO input/scanout; UTM application GUI automation was not exercised')
 result['limitations']+=['History keeps at most 32 URLs and offsets; traversal reloads and does not retain documents or restore form state','DOM/style/layout remains synchronous within the native bounded rendering profile','Native flex CSS/CSSOM uses45 longhands and metadata-complete admitted shorthands with 4096-byte text/serialized and 64-declaration bounds; component recursion bounded to32 levels; no Typed OM or getComputedStyle']
 result['limitations'].append('Upstream flex geometry uses the current native CPU painter; nested flex containers bounded to8; no full display-list renderer')
 result['limitations'].append('Native text controls use upstream intrinsic sizing and size reflection, static light UA colors and current shaped-value rendering; font pixels4..96, first4096 shaped code units,96-unit editing policy, no IME/selection/password widget support')
 result['limitations'] += ['An earlier normal run lost an automated address submission; cause remains unestablished. This record proves two subsequent complete cold boots and does not claim that intermittent input failure was fixed','The inherited text shaper still rejects malformed UTF-16 and a shaped prefix can split a surrogate pair; safe Unicode rendering is being implemented in the next owned selection experiment']
 (ROOT/'docs/ladybird-native-controls-verification.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS native default controls two-cold-boot verification and confirmed cleanup')
if __name__=='__main__':main()
