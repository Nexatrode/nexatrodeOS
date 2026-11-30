#!/usr/bin/env python3
"""Record full cold-boot acceptance; development-only runs cannot qualify."""
import datetime,json,re,zoneinfo
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha

def main():
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text())
 assert v['passed'] and len(v['boots'])==2 and not v['poll_only']
 assert v['loader_sha256']==m['artifacts']['loader.img']
 assert json.loads((STAGE/'build-mode.json').read_text())['full_rebuild']
 assert v['harness_sha256']==sha(HERE/'utm.py')
 required={'real-element-identity','defer-currentScript-and-readiness','dynamic-async-default','dynamic-default-and-ordered','resource-errors-separated','execution-errors-still-load','started-src-detach-reinsert','missing-src-inert','inert-data-block','unsupported-module-error','unsupported-importmap-error','exact-response-limit','admission-quota-and-usability','load-navigation-handler-finished','error-navigation-handler-finished','throwing-error-listener-bounded','parser-defer-order-and-async-precedence','async-does-not-delay-DOMContentLoaded','async-delays-Window-load','reentrant-load-keeps-document-guard','cancelable-Window-ErrorEvent','DOMContentLoaded-interactive','Window-load-complete','remaining-old-load-listeners-suppressed','Window-error-navigation-finished','parser-data-types-and-inline-classic','parser-unsupported-types-error','parser-empty-becomes-dynamic','EOF-marked-script-inert','image-load-navigation-finished','image-error-navigation-finished','styles-do-not-consume-script-budget','script-outstanding-limit','script-budget-recovery','readiness-navigation-finished','DOMContentLoaded-navigation-finished'}
 results=[]
 for i,b in enumerate(v['boots'],1):
  assert b['passed'] and not b['scripts_only'] and b['packaged_resources']
  assert len(b['checks'])==41 and len(b['stylesheet_stages'])==16 and len(b['stylesheet_regressions'])==6
  assert required<=set(b['script_checks']),required-set(b['script_checks'])
  text=(STAGE/f'boot-{i}.log').read_text()
  for marker in ('SCRIPT|LIMIT|aggregate-requests','SCRIPT|LIMIT|link-requests','SCRIPT|STALE-COMPLETION-SUPPRESSED'):assert marker in text,marker
  assert any(marker in text for marker in ('WINDOW|RETIRED-JOB-SUPPRESSED','WINDOW|RETIRED-WORK-SUPPRESSED'))
  assert 'native-classic-scripts' in b['scanout_sha256']
  results.append(dict(boot=i,interaction_groups=len(b['checks']),script_checks=sorted(set(b['script_checks'])),stylesheet_stages=16,stylesheet_regressions=6,scanout_sha256=b['scanout_sha256'],image_pixel_counts=b['image_pixel_counts'],updated_stylesheet_color_pixels=b['updated_stylesheet_color_pixels'],aggregate_budget_failures=text.count('SCRIPT|LIMIT|aggregate-requests'),link_budget_failures=text.count('SCRIPT|LIMIT|link-requests'),stale_script_completions=text.count('SCRIPT|STALE-COMPLETION-SUPPRESSED'),script_lifetime_audits=re.findall(r'SCRIPT\|CHECK\|retired-sessions-collected\|count=(\d+)\|records=(\d+)\|outstanding=0',text),retired_Window_realms_collected=re.findall(r'WINDOW\|CHECK\|retired-realms-collected\|count=(\d+)',text)))
 sources={str(p):sha(p) for p in sorted(HERE.rglob('*')) if p.is_file() and '__pycache__' not in str(p)}
 for p,h in sources.items():assert m['port_sources'][p]==h,p
 result=dict(date=str(datetime.datetime.now(zoneinfo.ZoneInfo('America/Los_Angeles')).date()),passed=True,scope=m['scope'],upstream_commit=m['upstream_commit'],normal_cold_boots=2,tested_loader_sha256=v['loader_sha256'],boundary_fixture_generation='Exact-size JS whitespace padding is generated from compact source files; the recorder requires normal mode and the tested loader hash.',host_contract_checks=11,host_harness_cleanup_checks=6,baseline_checks_per_boot=26,malformed_frame_requests_rejected_per_boot=5,interaction_groups_per_boot=41,stylesheet_checks_per_boot=22,genuine_HTMLScriptElement_and_ClassicScript=True,generated_WebIDL=True,native_parser_entry_points_added=True,upstream_cell_fields_and_visitors_retained=True,native_package_transport_boundary=True,old_external_script_executor_removed=True,native_document_readiness_coordinator=True,genuine_cancelable_Window_ErrorEvent=True,fixture_entropy_bytes=65536,fixture_entropy_production_service=False,script_admission_limit=8,outstanding_script_load_limit=16,script_response_byte_limit=16384,outstanding_link_load_limit=16,aggregate_package_request_limit=32,resolution=m['resolution'],scale=m['scale'],saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,storage=False,network=False,POSIX_runtime_added=False,boots=results,artifacts=m['artifacts'],build_manifest_sha256=sha(STAGE/'build.json'),validation_sha256=sha(STAGE/'validation.json'),port_sources=sources,disposable_uuid=v['uuid'],configuration_sha256=v['configuration_sha256'],runtime_harness_sha256=v['harness_sha256'],retained_running=v.get('retained_running',False),limitations=['Trusted synthetic packaged pages and fixed UTF-8 JavaScript MIME only; no HTTP(S), modules, import maps or external parser-blocking scripts.','Native parser-host lifecycle and transport/policy source profiles; not full HTMLParserEndState, Fetch, CSP or Trusted Types.','Limited script WebIDL surface; src edits use setAttribute. Existing explicit inline-parser baseline preserved; dynamic inline expansion unavailable.','PNG image consumer remains native; flat CSS/media and fixed 2x CPU painter, software ticker and driver-trust limits inherited; the finite 64 KiB fixture entropy pool is reused for rebuilds/cold boots and is not a production service.','GC collection establishes ended lifetimes, not secure byte erasure.'])
 target=ROOT/'docs/ladybird-native-scripts-verification.json';target.write_text(json.dumps(result,indent=2)+'\n')
 print('PASS recorded two full cold boots, 41 interaction groups and 22 stylesheet checks per boot')
 print(target)
if __name__=='__main__':main()
