# SPDX-License-Identifier: BSD-2-Clause
"""Publish only complete, current, diskless two-normal-cold-boot evidence."""
import importlib.util,json,subprocess
from pathlib import Path
from prepare import ROOT,HERE,PARENT,BASE,STAGE,sha,validate_base
from acceptance import require_evidence
from fingerprint import validate as validate_compilation
from selection_profile import validate as validate_generated
from runtime_utm import require_runtime
from contract import validate
spec=importlib.util.spec_from_file_location('selection_base_recorder',PARENT/'record.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
require_cleanup=parent.require_cleanup

def require_configuration(value,stage):
 assert value.get('configuration_sha256')==sha(stage/'config-visible.plist'),'disposable configuration mismatch'

def require_manifest(stage,manifest):
 for group in ('inputs','port_sources','licenses'):
  for path,digest in manifest[group].items():assert sha(Path(path))==digest,path
 for path,digest in manifest['artifacts'].items():assert sha(stage/path)==digest,path

def require_host(stage):
 from verify import HOST_SUITES
 value=json.loads((stage/'host-verification.json').read_text());assert value.get('passed') is True
 expected=[dict(path=str(path),count=count,source_sha256=sha(path)) for path,count in HOST_SUITES]
 expected.append(dict(path=str(HERE/'unicode/Cargo.toml'),count=8,source_sha256=sha(HERE/'unicode/lib.rs')))
 assert value['suites']==expected and value['total']==sum(item['count'] for item in expected),'stale host suite evidence'
 return expected

def require_owned_units(mode):
 units=mode.get('owned_units')
 assert isinstance(units,list) and units and all(isinstance(name,str) and name for name in units)
 assert len(units)==len(set(units)),'duplicate owned compilation unit'
 assert {'painter','HTMLInputElement','binding_HTMLInputElement','FormAssociatedElement','HTMLOrSVGOrMathMLElement'}<=set(units),'critical selection/control overlays are not owned'
 assert mode.get('development') is False and mode.get('all_owned_units_rebuilt') is True and mode.get('inherited_engine') is True
 return units

def main():
 validate_base();manifest=json.loads((STAGE/'build.json').read_text());value=json.loads((STAGE/'validation.json').read_text())
 require_cleanup(value);require_configuration(value,STAGE);require_manifest(STAGE,manifest);validate_compilation(HERE,STAGE);validate_generated(STAGE)
 assert len(value['boots'])==2 and value['poll_only'] is False
 assert value.get('runtime_only') is True and value['harness_sha256']==sha(HERE/'runtime_utm.py')
 assert value['loader_sha256']==sha(STAGE/'loader.img')==manifest['artifacts']['loader.img']
 require_runtime(value,STAGE);validate((STAGE/'input.system').read_text())
 mode=json.loads((STAGE/'build-mode.json').read_text());assert mode['development'] is False and mode['all_owned_units_rebuilt'] and mode['inherited_engine'] and mode['base_manifest_sha256']==sha(BASE/'build.json')
 require_owned_units(mode)
 runs=[]
 for index,boot in enumerate(value['boots'],1):
  require_evidence(boot);text=(STAGE/f'boot-{index}.log').read_text()
  for marker in ('HISTORY|COMMIT|kind=traverse','HISTORY|FOCUS-REVEAL','WINDOW|CHECK|retired-realms-collected','NHTTPS|CHECK|resources|ok=1','NHTTPS|CHECK|selection-fresh-tab|ok=1','SELECTION|CHECK|native-beforeinput-navigation-preserved','NHTTPS|CHECK|selection-replaced-control|ok=1'):
   assert marker in text,marker
  assert not any(marker in text for marker in ('LADYBIRD|FAIL|','MON|ERROR','VMFault','WINDOW|STALE-CALLBACK|FAIL','SCRIPT|OLD-DOCUMENT-EVAL','SCRIPT|JS-ASSERT-ERROR','SCRIPT|UNHANDLED-EXCEPTION'))
  for name,digest in boot['scanout_sha256'].items():assert sha(STAGE/f'boot-{index}-{name}.ppm')==digest,name
  runs.append(dict(boot=index,interaction_groups=len(boot['checks']),selection=boot['selection'],selection_pixels=boot['selection_pixels'],rejection_pixels=boot['rejection_pixels'],controls=boot['controls'],raster_work=boot['raster_work'],flex=boot['flex'],inline_style=boot['inline_style'],history=boot['history'],focus=boot['focus'],scanout_sha256=boot['scanout_sha256'],log_sha256=sha(STAGE/f'boot-{index}.log')))
 suites=require_host(STAGE)
 undefined=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/'libweb_probe.elf')],text=True).strip();assert undefined=='w _user_strerror',undefined
 result=parent.record_result(manifest,runs,suites)
 result.update(inherited_engine=True,owned_compilation_units=mode['owned_units'],host_test_count=sum(item['count'] for item in suites),configuration_sha256=value['configuration_sha256'],compile_fingerprints_sha256=sha(STAGE/'compile-fingerprints.json'),generated_inputs_sha256=sha(STAGE/'generated-inputs.json'),rust_dependencies_sha256=sha(STAGE/'rust-dependencies.json'),qmp_only=True,runtime_only=True,utm_application_used=False,utm_registered=False,disposable_fixture_deleted=True,fixture_uuid=value['uuid'],fixture_bundle=value['bundle'],runtime_identity=value['runtime_identity'],runtime_version=value['runtime_version'],process_cleanup=value['process_cleanup'],runtime_commands_sha256={f'runtime-command-{i}.json':sha(STAGE/f'runtime-command-{i}.json') for i in (1,2)})
 result['limitations'] += ['History holds32 URLs/offsets; traversal reloads without retained documents/form-state restoration','DOM/style/layout remains synchronous; native CPU painter supports the existing bounded45-property flex profile, not full upstream display lists','Text controls: forced-LTR, static light UA, fonts4..96px, shape windows4096 UTF16 units, grapheme segmentation65536 units, resulting interactive growth96 units; oversized cases recover to page error','Programmatic DOM range changes preserve horizontal view, matching pinned upstream UI-only scrolling; native movement and active geometry changes follow the caret','Steady caret and interpolated ligature positions; no GDEF caret service, bidi editing, IME, rich contenteditable, password widgets or clipboard','Real HTMLElement focus/blur bindings use the bounded native input/button focus backend; no nested-frame/shadow focus-chain service','QMP wheel-up fixture events did not produce guest scroll; page-scroll-preserving-focus regression uses acknowledged PageUp, not verified native wheel support','Native repeat flag/keyup defaults were tested through real DOM events from an owned C++ utility; hardware repeat generation was not exercised','Installed UTM runtime launched directly with HVF and real VirtIO input/scanout; UTM application GUI automation not exercised','An earlier automated address submission stall remains unclassified; two subsequent complete boots do not prove that intermittent input issue fixed','Earlier development fixture named top-level function could not resolve a top-level cases binding. Cause uninvestigated; explicit lexical IIFE fixtures used; no general global-environment fix claimed']
 (ROOT/'docs/ladybird-native-selection-verification.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS native selection two-normal-cold-boot verification, source seals and exact cleanup')
if __name__=='__main__':main()
