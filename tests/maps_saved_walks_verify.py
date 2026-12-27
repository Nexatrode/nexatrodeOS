#!/usr/bin/env python3
"""Audit the exact stopped disposable saved-walk desktop/mobile runtimes."""
import hashlib,importlib.util,json,plistlib,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];CTL='/Applications/UTM.app/Contents/MacOS/utmctl'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(mode):
 stage=ROOT/'build'/mode/'maps-saved-walks';assert (stage/'.disposable-build').is_file()
 m=json.loads((stage/'build.json').read_text());s=json.loads((stage/'session.json').read_text());data=Path(s['bundle']).resolve()/'Data'
 assert data.parent.parent==stage and m['saved_data_used'] is s['saved_data_used'] is False
 assert subprocess.check_output([CTL,'status',s['uuid']],text=True,timeout=30).strip()=='stopped'
 cfg=plistlib.loads((data.parent/'config.plist').read_bytes());assert cfg['Information']['UUID']==s['uuid'] and cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor'] and [x['ImageName'] for x in cfg['Drive']]==['blank.img','maps.img']
 assert not any((data/n).is_symlink() for n in ('blank.img','maps.img','loader.img'))
 assert json.loads((data/'build-manifest.json').read_text())==m
 assert sha(stage/'loader.img')==sha(data/'loader.img')==m['loader_sha256']==s['loader_sha256']
 assert all(sha(ROOT/n)==h for n,h in m['sources'].items()) and all(sha(stage/n)==h for n,h in m['artifacts'].items())
 out=stage/'saved-walks-verification';r=json.loads((out/'validation.json').read_text());assert r['passed'] and not r['saved_data_used'] and not r['pixel_wifi_touched'] and r['uuid']==s['uuid'] and r['loader_sha256']==m['loader_sha256']
 assert sha(out/'harness-used.py')==sha(ROOT/'tests/maps_saved_walks_utm.py')
 assert r['walks']==2 and r['region_version']==2 and r['route_cm']==62551 and r['encrypted_payload_bytes']==3840 and r['saved_place_capacity']==16 and r['saved_walk_capacity']==6
 assert len(r['checks'])>=9 and any('updated damaged map' in x for x in r['checks']) and len(r['lock_observations'])>=2 and all(x['query_observation_erased'] for x in r['lock_observations'])
 # The public graph deliberately damaged by the test must be repaired on this
 # exact disk; private-bank fault injection remains separate at 1 MiB.
 with (data/'maps.img').open('rb') as f:
  f.seek(2*1024*1024);catalogs=[f.read(4096),f.read(4096)];valid=[c for c in catalogs if c[:8]==b'NXMRCT01' and hashlib.sha256(c[:1024]).digest()==c[1024:1056]];c=max(valid,key=lambda c:struct.unpack_from('<Q',c,8)[0]);bank,present=struct.unpack_from('<II',c,16+3*136+128);assert bank<2 and present==2
  base=64*1024*1024+(6+bank)*32*1024*1024;f.seek(base);directory=f.read(8192);assert hashlib.sha256(directory).digest()==c[16+3*136+80:16+3*136+112]
  at,n=struct.unpack_from('<QQ',directory,256+66*80);f.seek(base+at);assert hashlib.sha256(f.read(n)).hexdigest()==m['map_region']['storage_regions']['walking']['sha256']
 spec=importlib.util.spec_from_file_location('session',ROOT/'experiments/desktop-apps/session.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 layout=json.loads((stage/'session-layout.json').read_text());boot={tuple(x) for x in layout['boot_ranges']};covered=0
 for name,image in (('offline_map','offline-map.elf'),('map_store','map-store.elf')):
  base=layout['children'][name][0];_,segments=mod.program(stage/image)
  for kind,flags,_,va,_,_,mem,_ in segments:
   if kind==1 and flags&2:
    at=va&~4095;length=((va+mem+4095)&~4095)-at;assert (base+at,length) in boot;covered+=length
 contract=json.loads((stage/'files-contract-validation.json').read_text());assert contract['passed'] and contract['picker_in_managed_erase_group'] and len(contract['rejected'])==5
 r.update(all_source_and_runtime_hashes_verified=True,repaired_public_graph_hash_verified=True,executed_harness_sha256=sha(out/'harness-used.py'),writable_renderer_and_route_worker_bytes_in_supervised_scrub=covered,artifacts=m['artifacts'],disposable_library_source=json.loads((stage/'disposable-library-source.json').read_text()))
 s.update(saved_walks_passed=True,test_passed=True,scope="searchable endpoints, encrypted saved walks, region updates and error recovery, OS lock/restart and torn saves");(stage/'session.json').write_text(json.dumps(s,indent=2)+'\n');return r
if __name__=='__main__':
 import sys
 sys.path.insert(0,str(ROOT/'experiments/desktop-apps'))
 runs={mode:audit(mode) for mode in ('desktop-apps','mobile-browser')}
 report=dict(passed=True,verifier_sha256=sha(Path(__file__)),date='2026-11-28',saved_data_used=False,pixel_wifi_touched=False,disposable_vms_stopped=True,runs=runs,host_checks=['saved-walk schema and capacity under ASan/UBSan','seven Rust crypto and key-envelope tests, including old-format migration, wrong keys, tampering and sector-cut newest-bank writes','five private authority negative/positive checks'],scope='Manual offline endpoint plans; fresh route computation after every open; no GPS or live positioning')
 (ROOT/'docs/maps-saved-walks-verification.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS exact desktop/mobile saved-walk runtimes, source hashes, private storage, region updates, lock/restart and torn-save recovery')
