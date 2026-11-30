# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,json,re,subprocess,sys
from pathlib import Path
from prepare import ROOT,HERE,PARENT,BASE,STAGE,sha
from contract import validate
from fingerprint import validate as validate_compilation
spec=importlib.util.spec_from_file_location('history_parent_record',PARENT/'record.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
require_cleanup=parent.require_cleanup
record_result=parent.record_result

def require_configuration(v,stage):
 assert v.get('configuration_sha256')==sha(stage/'config-visible.plist'),'disposable configuration mismatch'

def main():
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text());require_cleanup(v);require_configuration(v,STAGE);validate_compilation(HERE,STAGE)
 assert len(v['boots'])==2 and not v['poll_only']
 mode=json.loads((STAGE/'build-mode.json').read_text());assert mode['all_owned_units_rebuilt'] and mode['inherited_engine'] and mode['base_manifest_sha256']==sha(BASE/'build.json')
 assert v['harness_sha256']==sha(HERE/'utm.py') and v['loader_sha256']==sha(STAGE/'loader.img')==m['artifacts']['loader.img']
 validate((STAGE/'input.system').read_text())
 for group in ('inputs','port_sources','licenses'):
  for path,digest in m[group].items():assert sha(Path(path))==digest,path
 for path,digest in m['artifacts'].items():assert sha(STAGE/path)==digest,path
 runs=[]
 for index,boot in enumerate(v['boots'],1):
  assert boot['passed'] and not boot['development'] and len(boot['checks'])>=18
  assert boot['history'] and all(boot['history'].values()) and boot['focus'] and all(boot['focus'].values())
  text=(STAGE/f'boot-{index}.log').read_text()
  for marker in ('HISTORY|COMMIT|kind=traverse','HISTORY|FOCUS-REVEAL','WINDOW|CHECK|retired-realms-collected','NHTTPS|CHECK|resources|ok=1'):assert marker in text,marker
  assert not any(s in text for s in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL'))
  for name,digest in boot['scanout_sha256'].items():assert sha(STAGE/f'boot-{index}-{name}.ppm')==digest,name
  runs.append(dict(boot=index,interaction_groups=len(boot['checks']),history=boot['history'],focus=boot['focus'],scanout_sha256=boot['scanout_sha256'],log_sha256=sha(STAGE/f'boot-{index}.log')))
 suites=[]
 for path,count in ((HERE/'verify.py',16),(HERE/'harness_test.py',7),(HERE/'fingerprint_test.py',7)):
  r=subprocess.run([sys.executable,str(path)],capture_output=True,text=True);out=r.stdout+r.stderr;assert r.returncode==0 and re.search(f'Ran {count} tests',out),out[-5000:];suites.append(dict(path=str(path),count=count))
 result=record_result(m,runs,suites);result.update(inherited_engine=True,owned_compilation_units=mode['owned_units'],configuration_sha256=v['configuration_sha256'],compile_fingerprints_sha256=sha(STAGE/'compile-fingerprints.json'))
 result['limitations']+=['History keeps at most 32 URLs and offsets; traversal reloads and does not retain documents or restore form state','DOM/style/layout remains synchronous within the native bounded rendering profile']
 (ROOT/'docs/ladybird-native-history-verification.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS native history two-cold-boot verification and confirmed cleanup')
if __name__=='__main__':main()
