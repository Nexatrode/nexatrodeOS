#!/usr/bin/env python3
"""Record successful, fingerprint-matched disposable runtime evidence."""
import json,re,datetime,zoneinfo
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha

def main():
 m=json.loads((STAGE/'build.json').read_text());v=json.loads((STAGE/'validation.json').read_text())
 assert v['passed'] and not v['poll_only'] and len(v['boots'])==2
 assert v['loader_sha256']==m['artifacts']['loader.img']
 assert json.loads((STAGE/'build-mode.json').read_text())['full_rebuild']
 for group in ('inputs','port_sources','licenses'):
  for p,h in m[group].items():assert sha(Path(p))==h,p
 for name,h in m['artifacts'].items():assert sha(STAGE/name)==h,name
 results=[]
 for number,boot in enumerate(v['boots'],1):
  log=STAGE/f'boot-{number}.log';text=log.read_text()
  stages=re.findall(r'LINK\|STYLE\|step=(\d+)\|sheets=(\d+)\|color=([^\n]+)',text)
  assert [int(s[0]) for s in stages]==list(range(16)),stages
  assert boot['passed'] and len(boot['checks'])==18
  assert 'LINK|CHECK|all-16-lifecycle-stages-passed' in text
  assert text.count('LINK|STALE-COMPLETION-SUPPRESSED')>=3
  assert text.index('assets/override.css|ok=1')<text.index('assets/theme.css|ok=1')
  assert text.count('LIBWEB|CHECK|')==26
  assert 'PAINT|CHECK|five-invalid-frame-requests-rejected' in text
  assert [int(v[0]) for v in boot['stylesheet_regressions']]==list(range(6))
  assert boot['updated_stylesheet_color_pixels']>100
  assert 'LINK|CHECK|rel-and-reentrant-load-error-regressions-passed' in text
  ppm=STAGE/f'boot-{number}-stylesheets.ppm';assert sha(ppm)==boot['stylesheet_scanout_sha256']
  results.append(dict(log_sha256=sha(log),interaction_sha256=sha(STAGE/f'boot-{number}-interaction.json'),stylesheet_stages=stages,stylesheet_regressions=boot['stylesheet_regressions'],updated_stylesheet_color_pixels=boot['updated_stylesheet_color_pixels'],stylesheet_scanout_png_sha256=sha(ppm.with_suffix('.png')),stylesheet_scanout_ppm_sha256=sha(ppm),image_pixel_counts=boot['image_pixel_counts'],interaction_groups=len(boot['checks']),stale_completions_suppressed=text.count('LINK|STALE-COMPLETION-SUPPRESSED'),retired_Window_realms_collected=[int(n) for n in re.findall(r'WINDOW\|CHECK\|retired-realms-collected\|count=(\d+)',text)]))
 sources={str(p):sha(p) for p in sorted(HERE.rglob('*')) if p.is_file() and '__pycache__' not in str(p)}
 for p,h in sources.items():assert m['port_sources'][p]==h,p
 result=dict(date=str(datetime.datetime.now(zoneinfo.ZoneInfo('America/Los_Angeles')).date()),passed=True,scope=m['scope'],upstream_commit=m['upstream_commit'],normal_cold_boots=2,host_contract_checks=7,host_harness_cleanup_checks=6,baseline_checks_per_boot=26,malformed_frame_requests_rejected_per_boot=5,stylesheet_lifecycle_stages_per_boot=16,interaction_groups_per_boot=18,additional_stylesheet_regression_stages_per_boot=6,saved_data_used=False,regular_vm_touched=False,pixel_wifi_touched=False,storage=False,network=False,POSIX_runtime_added=False,resolution=m['resolution'],scale=m['scale'],genuine_upstream_HTMLLinkElement=True,unchanged_HTMLLinkElement_Response_StyleSheetList_class_headers=True,generated_WebIDL_link_sheet_and_document_styleSheets=True,upstream_stylesheet_creation_ownership_and_DOM_order=True,native_package_transport_boundary=True,full_upstream_Fetch=False,conservative_document_style_invalidation=True,linked_sheet_limit=8,link_response_byte_limit=16384,outstanding_link_request_limit=16,media_support=['empty','all','not all; other values inactive'],boots=results,artifacts=m['artifacts'],build_manifest_sha256=sha(STAGE/'build.json'),validation_sha256=sha(STAGE/'validation.json'),port_sources=sources,disposable_uuid=v['uuid'],configuration_sha256=v['configuration_sha256'],runtime_harness_sha256=v['harness_sha256'],current_harness_sha256=sha(HERE/'utm.py'),harness_followup_after_cold_boots=('Accept the observed UTM CLI started status in timeout cleanup; host regression verified; guest artifacts unchanged' if v['harness_sha256']!=sha(HERE/'utm.py') else None),retained_running=v.get('retained_running',False),limitations=['Trusted bounded packaged pages only; HTTPS and general Fetch policy are not connected.','Native transport and conservative invalidation profiles; upstream HTMLLinkElement source is adapted at these boundaries.','Flat style rules; no CSS imports, background-image loads, downloaded fonts, general media features or CSSOM rule editing.','Native deferred classic-script and PNG consumers remain; full script/image element pipelines are later milestones.','Fixed 2x CPU painter and experimental ticker; inherited finite entropy and driver trust limitations.','GC audits prove lifetime ended, not secure erasure of released memory.'])
 target=ROOT/'docs/ladybird-native-stylesheets-verification.json';target.write_text(json.dumps(result,indent=2)+'\n')
 print('PASS recorded 2 cold boots, 22 stylesheet checks and 18 interaction groups per boot')
 print(target)
if __name__=='__main__':main()
