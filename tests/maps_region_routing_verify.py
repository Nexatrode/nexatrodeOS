#!/usr/bin/env python3
"""Audit exact stopped disposable full-region routing runtimes and public data."""
import hashlib,importlib.util,json,plistlib,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CTL='/Applications/UTM.app/Contents/MacOS/utmctl'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(mode,pin):
 stage=ROOT/'build'/mode/'maps-region-routing';assert (stage/'.disposable-build').is_file()
 m=json.loads((stage/'build.json').read_text());session=json.loads((stage/'session.json').read_text());data=Path(session['bundle']).resolve()/'Data'
 assert data.parent.parent==stage and m['saved_data_used'] is session['saved_data_used'] is False
 assert subprocess.check_output([CTL,'status',session['uuid']],text=True).strip()=='stopped'
 cfg=plistlib.loads((data.parent/'config.plist').read_bytes());assert cfg['Information']['UUID']==session['uuid'] and cfg['System']['CPUCount']==4 and cfg['QEMU']['Hypervisor'] and [x['ImageName'] for x in cfg['Drive']]==['blank.img','maps.img']
 assert not any((data/n).is_symlink() for n in ('blank.img','maps.img','loader.img'))
 assert json.loads((data/'build-manifest.json').read_text())==m
 assert sha(stage/'loader.img')==sha(data/'loader.img')==session['loader_sha256']==m['loader_sha256']
 assert all(sha(ROOT/n)==h for n,h in m['sources'].items()) and all(sha(stage/n)==h for n,h in m['artifacts'].items())
 out=stage/'region-routing-verification';r=json.loads((out/'validation.json').read_text());assert r['passed'] and not r['saved_data_used'] and not r['pixel_wifi_touched'] and r['uuid']==session['uuid'] and r['loader_sha256']==m['loader_sha256']
 assert sha(out/'harness-used.py')==sha(ROOT/'tests/maps_region_routing_utm.py')
 assert len(r['samples'])==6 and r['nodes']==100068 and r['arcs']==210694
 assert all(x['cm']==x['reference_cm'] and 1<x['points']<=4096 and 0<x['directions']<=128 and x['visited']<=100068 and x['cache_payload_bytes']==1048576 and 64<x['page_reads']<2000 and x['evictions']>0 for x in r['samples'])
 assert len({x['fixed_routing_bytes'] for x in r['samples']})==1
 forward=next(x for x in r['samples'] if x['label']=='north-to-south');assert forward['cm']>2000000 and forward['visited']>65536
 required=('full imported-region','local reference','long routes outside','long-route directions','manual taps distinguish','Clear cancels','OS lock erases','a corrupted public')
 assert all(any(c.startswith(s) for c in r['checks']) for s in required)
 assert len(r['lock_observations'])==1 and r['lock_observations'][0]['query_observation_erased'] and r['lock_observations'][0]['route_active_before_navigation']
 assert r['graph_sha256']==pin['sha256']==m['map_region']['storage_regions']['walking']['sha256']
 assert 'MAPBUNDLE|STAGED|all pages and search verified' in (out/'initial-import.log').read_text(errors='replace')
 # Verify that the deliberately damaged public page was restored on this exact disk.
 with (data/'maps.img').open('rb') as f:
  f.seek(2*1024*1024);catalogs=[f.read(4096),f.read(4096)];valid=[c for c in catalogs if c[:8]==b'NXMRCT01' and hashlib.sha256(c[:1024]).digest()==c[1024:1056]];c=max(valid,key=lambda c:struct.unpack_from('<Q',c,8)[0]);bank,present=struct.unpack_from('<II',c,16+3*136+128);assert bank<2 and present==2
  base=64*1024*1024+(6+bank)*32*1024*1024;f.seek(base);directory=f.read(8192);assert hashlib.sha256(directory).digest()==c[16+3*136+80:16+3*136+112];assert struct.unpack_from('<I',directory,8)[0]==4
  at,n=struct.unpack_from('<QQ',directory,256+66*80);assert n==pin['bytes'];f.seek(base+at);raw=f.read(n);assert hashlib.sha256(raw).hexdigest()==pin['sha256'] and hashlib.sha256(raw[:16384]).digest()==directory[128:160]
 # Every current writable ELF segment, including the larger routing BSS, is in
 # the generated supervisor erase ranges; do not rely on old image sizes.
 spec=importlib.util.spec_from_file_location('session',ROOT/'experiments/desktop-apps/session.py');session_mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(session_mod)
 layout=json.loads((stage/'session-layout.json').read_text());boot={tuple(x) for x in layout['boot_ranges']};covered=0
 for name,image in (('offline_map','offline-map.elf'),('map_store','map-store.elf')):
  base=layout['children'][name][0];_,segments=session_mod.program(stage/image)
  for kind,flags,_,va,_,_,mem,_ in segments:
   if kind==1 and flags&2:
    at=va&~4095;length=((va+mem+4095)&~4095)-at;assert (base+at,length) in boot;covered+=length
 frames=[int(line.split('\t')[1]) for line in (stage/'maps-store.su').read_text().splitlines()];assert max(frames)<=8192
 contract=json.loads((stage/'files-contract-validation.json').read_text());assert contract['passed'] and contract['picker_in_managed_erase_group'] and len(contract['rejected'])==5
 r.update(all_source_and_runtime_hashes_verified=True,executed_harness_sha256=sha(out/'harness-used.py'),repaired_public_graph_hash_verified=True,current_writable_elf_bytes_in_supervised_scrub=covered,max_store_stack_frame=max(frames),store_stack_bytes=16384,artifacts=m['artifacts'])
 session.update(region_routing_passed=True);(stage/'session.json').write_text(json.dumps(session,indent=2)+'\n');return r
if __name__=='__main__':
 import sys
 sys.path.insert(0,str(ROOT/'experiments/desktop-apps'))
 pin=json.loads((ROOT/'experiments/comaps-native/walk-region-source.json').read_text());host=json.loads((ROOT/'build/maps-region-routing-data/host-validation.json').read_text());assert host['passed'] and host['graph_sha256']==pin['sha256']
 runs={mode:audit(mode,pin) for mode in ('mobile-browser','desktop-apps')}
 report=dict(passed=True,date='2026-11-28',saved_data_used=False,pixel_wifi_touched=False,disposable_vms_stopped=True,scope='Entire imported Liechtenstein supported walking graph; manual offline planning without GPS',graph=pin,host=host,runs=runs,timing_scope='Guest route elapsed times include header/page I/O, cooperative CPU work and scheduling. Host load uncontrolled.',memory_scope='Paged cache payload is fixed at 1 MiB. Fixed routing bytes also include the node-state cap, metadata and legacy compatibility cache; existing import workspace, geometry/frames and UI copy are separate.')
 (ROOT/'docs/maps-region-routing-verification.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS exact desktop/mobile full-region routes, bounded page cache, coverage, cancellation, lock/restart and repaired corruption')
