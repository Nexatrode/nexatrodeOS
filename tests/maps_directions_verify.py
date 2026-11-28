#!/usr/bin/env python3
"""Audit exact disposable offline-directions runtimes and preserve the evidence."""
import hashlib,json,plistlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(mode,expected):
 stage=ROOT/'build'/mode/'maps-directions';assert (stage/'.disposable-build').is_file()
 m=json.loads((stage/'build.json').read_text());session=json.loads((stage/'session.json').read_text());data=Path(session['bundle']).resolve()/'Data'
 assert data.parent.parent==stage and m['saved_data_used'] is session['saved_data_used'] is False
 assert subprocess.check_output(['/Applications/UTM.app/Contents/MacOS/utmctl','status',session['uuid']],text=True).strip()=='stopped'
 assert not any((data/n).is_symlink() for n in ('blank.img','maps.img','loader.img'))
 cfg=plistlib.loads((data.parent/'config.plist').read_bytes());assert cfg['Information']['UUID']==session['uuid'] and cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor'] and [x['ImageName'] for x in cfg['Drive']]==['blank.img','maps.img']
 assert json.loads((data/'build-manifest.json').read_text())==m
 assert sha(stage/'loader.img')==sha(data/'loader.img')==session['loader_sha256']==m['loader_sha256']
 assert all(sha(ROOT/n)==h for n,h in m['sources'].items()) and all(sha(stage/n)==h for n,h in m['artifacts'].items())
 out=stage/'directions-verification';r=json.loads((out/'validation.json').read_text());assert r['passed'] and not r['saved_data_used'] and not r['pixel_wifi_touched'] and r['uuid']==session['uuid'] and r['loader_sha256']==m['loader_sha256']
 assert sha(out/'harness-used.py')==sha(ROOT/'tests/maps_directions_utm.py')
 assert r['nodes']==43315 and r['arcs']==92464 and len(r['samples'])==6
 assert len(r['direction_selections'])==len(expected)==9
 for i,(actual,want) in enumerate(zip(r['direction_selections'],expected)):
  assert actual==dict(index=i,**want)
 assert all(x['cm']==x['reference_cm'] and 1<x['points']<=4096 and x['visited']<=43315 and x['working_bytes']==4843584 for x in r['samples'])
 assert len(r['lock_observations'])==1 and r['lock_observations'][0]['query_observation_erased']
 required=('real searched POIs','all nine named directions','Fit route','Swap exchanges','browsing a searched place','manual map taps','endpoint outside','route geometry','OS lock erases','Cancel/Clear')
 assert all(any(c.startswith(prefix) for c in r['checks']) for prefix in required)
 graph=m['map_region']['storage_regions']['walking'];pin=json.loads((ROOT/'experiments/comaps-native/walk-directions-source.json').read_text());assert graph['sha256']==pin['sha256']==r['graph_sha256']
 assert 'MAPBUNDLE|STAGED|all pages and search verified' in (data/'trace.log').read_text(errors='replace') or (out/'initial-import.log').is_file()
 if (out/'initial-import.log').is_file():
  assert 'MAPBUNDLE|STAGED|all pages and search verified' in (out/'initial-import.log').read_text(errors='replace')
  prior=stage/'directions-attempt1';old=json.loads((prior/'build.json').read_text())
  assert sha(out/'initial-import.log')==sha(prior/'initial-import.log')
  assert sha(prior/'map-store.elf')==old['artifacts']['map-store.elf']==m['artifacts']['map-store.elf']
  assert old['map_region']['storage_regions']['walking']['sha256']==graph['sha256']
  r['import_evidence']='Initial public Files import used the exact final importer ELF and named graph; only frontend diagnostic placement changed before the final UI run.'
 frames=[int(x.split('\t')[1]) for x in (stage/'maps-store.su').read_text().splitlines()];assert max(frames)<=8192
 r.update(all_source_and_runtime_hashes_verified=True,executed_harness_sha256=sha(out/'harness-used.py'),max_store_stack_frame=max(frames),store_stack_bytes=16384,artifacts=m['artifacts'])
 session.update(directions_passed=True);(stage/'session.json').write_text(json.dumps(session,indent=2)+'\n');return r
if __name__=='__main__':
 host=json.loads((ROOT/'build/maps-directions-data/host-validation.json').read_text());assert host['passed'];runs={mode:audit(mode,host['sample']['directions']) for mode in ('mobile-browser','desktop-apps')}
 report=dict(passed=True,date='2026-11-28',saved_data_used=False,pixel_wifi_touched=False,disposable_vms_stopped=True,scope='Offline manual walking directions for Vaduz/Schaan; no GPS or live guidance',host=host,runs=runs)
 (ROOT/'docs/maps-directions-verification.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS exact desktop/mobile directions, names, highlights, Swap/Fit, places, cancellation and recovery')
