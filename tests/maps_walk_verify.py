#!/usr/bin/env python3
"""Audit the exact disposable walking runtimes and preserve verification evidence."""
import hashlib,json,plistlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(mode):
 stage=ROOT/'build'/mode/'maps-walking';assert (stage/'.disposable-build').is_file()
 m=json.loads((stage/'build.json').read_text());session=json.loads((stage/'session.json').read_text());data=Path(session['bundle']).resolve()/'Data'
 assert data.parent.parent==stage and m['saved_data_used'] is session['saved_data_used'] is False
 assert not any((data/n).is_symlink() for n in ('blank.img','maps.img','loader.img'))
 cfg=plistlib.loads((data.parent/'config.plist').read_bytes());assert cfg['Information']['UUID']==session['uuid'] and cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor']
 assert [d['ImageName'] for d in cfg['Drive']]==['blank.img','maps.img']
 assert json.loads((data/'build-manifest.json').read_text())==m
 assert sha(stage/'loader.img')==sha(data/'loader.img')==session['loader_sha256']==m['loader_sha256']
 assert all(sha(ROOT/n)==h for n,h in m['sources'].items()) and all(sha(stage/n)==h for n,h in m['artifacts'].items())
 out=stage/'walking-verification';r=json.loads((out/'validation.json').read_text());assert r['passed'] and not r['saved_data_used'] and not r['pixel_wifi_touched'] and r['uuid']==session['uuid'] and r['loader_sha256']==m['loader_sha256']
 assert sha(out/'harness-used.py')==sha(ROOT/'tests/maps_walk_utm.py')
 assert r['nodes']==43315 and r['arcs']==92464 and len(r['samples'])==4
 required=('real searched POIs','manual map taps','endpoint outside','route geometry','OS lock erases','Cancel/Clear')
 assert all(any(c.startswith(prefix) for c in r['checks']) for prefix in required)
 assert all(x['cm']==x['reference_cm']==62551 and 1<x['points']<=4096 and x['visited']<=43315 and x['working_bytes']==4554808 for x in r['samples'])
 assert any(x['label']=='manual-map-endpoints' for x in r['samples']) and len(r['lock_observations'])==1 and r['lock_observations'][0]['query_observation_erased']
 graph=m['map_region']['storage_regions']['walking'];pin=json.loads((ROOT/'experiments/comaps-native/walk-source.json').read_text());assert graph['sha256']==pin['sha256']==r['graph_sha256']
 frames=[int(x.split('\t')[1]) for x in (stage/'maps-store.su').read_text().splitlines()];assert max(frames)<=8192
 # The initial package import ran before the UI-only coordinate fix; verify
 # that the exact importer ELF was unchanged, rather than crediting an old UI.
 prior=stage/'walking-attempt1'
 old=json.loads((prior/'build.json').read_text());assert old['artifacts']['map-store.elf']==m['artifacts']['map-store.elf']
 assert 'MAPBUNDLE|STAGED|all pages and search verified' in (prior/'trace.log').read_text(errors='replace')
 r.update(all_compiled_source_and_runtime_hashes_verified=True,executed_harness_sha256=sha(out/'harness-used.py'),max_store_stack_frame=max(frames),store_stack_bytes=16384,artifacts=m['artifacts'],import_evidence='walking-attempt1/trace.log; importer ELF identical after UI coordinate fix')
 (out/'audited-validation.json').write_text(json.dumps(r,indent=2)+'\n');session.update(walking_passed=True,walking_validation=str(out/'audited-validation.json'));(stage/'session.json').write_text(json.dumps(session,indent=2)+'\n');return r
if __name__=='__main__':
 runs={mode:audit(mode) for mode in ('mobile-browser','desktop-apps')};host=json.loads((ROOT/'build/maps-walk-data/host-tests/validation.json').read_text());assert host['passed'] and host['import_check']
 report=dict(passed=True,date='2026-11-28',saved_data_used=False,pixel_wifi_touched=False,scope='Offline manual walking preview in Vaduz/Schaan; no GPS or turn-by-turn navigation',graph=json.loads((ROOT/'experiments/comaps-native/walk-source.json').read_text()),host=host,runs=runs,timing_scope='Worker calculation elapsed time includes CPU, IPC continuation and scheduling, excludes initial graph read/validation and presentation. Host load uncontrolled.',memory_scope='4,554,808 bytes is the fixed graph cache plus routing job, excluding existing import workspace, geometry, frames, UI result copy and legacy search storage.',fixes=['Convert map taps below the vertical midpoint in floating point; prevent unsigned coordinate wrap.'])
 (ROOT/'docs/maps-walking-verification.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS exact desktop/mobile walking builds, routes, coordinate fix, cancellation and recovery')
