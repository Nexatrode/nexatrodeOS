#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bundle existing bounded spatial pages/search into a streaming local import."""
import hashlib,importlib.util,json,os,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('local_map_pack',HERE/'local_pack.py');local=importlib.util.module_from_spec(spec);spec.loader.exec_module(local)
DIRECTORY=8192;LIMIT=32*1024*1024;EXTENT=32*1024*1024;DISK_BYTES=384*1024*1024
SEGMENT=struct.Struct('<QQ32s4d');assert SEGMENT.size==80

def package(spatial,search,profile,name,region,version,output,*,routing=None):
    assert region in (0,1,2,3) and 0<version<2**64-1
    directory=bytearray(DIRECTORY);at=DIRECTORY;segments=[]
    for p in profile['pages']:
        assert p['bytes']<=local.LIMIT
        segments.append(dict(p,offset=at));at+=(p['bytes']+511)&~511
    assert len(segments)==65
    q=profile['search'];segments.append(dict(q,offset=at,bounds=[0.,0.,0.,0.]));at+=(q['bytes']+511)&~511
    if routing is not None:
        assert q.get('header_sha256');rp=Path(routing).resolve();assert rp.is_relative_to(HERE.parents[1]/'build') and not Path(routing).is_symlink();n=rp.stat().st_size;assert 128<=n<=local.LIMIT
        raw=rp.read_bytes()
        if raw[:8]==b'NXWPG001':
            version_graph,nodes,arcs,names,page_bytes,pages,np,ap,sp,reserved,length=struct.unpack_from('<10IQ',raw,8)
            assert version_graph==1 and 2<=nodes<=131072 and 0<arcs<=262144 and 0<names<=4096 and page_bytes==16384 and pages<=504 and pages==np+ap+sp and not reserved and n==length==(pages+1)*page_bytes
            assert struct.unpack_from('<4d',raw,56)==tuple(profile['bounds'][i]-profile['origin'][i%2] for i in range(4)) and struct.unpack_from('<2d',raw,88)==tuple(profile['origin'])
            for i in range(pages):assert hashlib.sha256(raw[(i+1)*page_bytes:(i+2)*page_bytes]).digest()==raw[256+i*32:288+i*32]
        else:
            assert n<=3*1024*1024 and raw[:8]==b'NXWALK01';graph_version,nodes,arcs,ns,es,hs=struct.unpack_from('<6I',raw,8);assert graph_version in (1,2) and 2<=nodes<=65536 and 0<arcs<=196608 and (ns,es,hs)==(16,8,128)
            names,stride=struct.unpack_from('<II',raw,32);assert graph_version==1 or (0<names<=4096 and stride==64)
            assert n==128+nodes*16+arcs*8+(arcs*4+names*64 if graph_version==2 else 0)
        segments.append(dict(offset=at,bytes=n,sha256=hashlib.sha256(rp.read_bytes()).hexdigest(),bounds=profile['bounds']));at+=(n+511)&~511
    assert DIRECTORY<at<=LIMIT
    paged_routing=routing is not None and raw[:8]==b'NXWPG001'
    struct.pack_into('<8sIIQ2d4d16sQ',directory,0,b'NXMPGD01',4 if paged_routing else 3 if routing is not None else 2 if q.get('header_sha256') else 1,65,at,*profile['origin'],*profile['bounds'],local.identity(name),version)
    if q.get('header_sha256'):directory[96:128]=bytes.fromhex(q['header_sha256'])
    if paged_routing:directory[128:160]=hashlib.sha256(raw[:16384]).digest()
    for i,s in enumerate(segments):SEGMENT.pack_into(directory,256+i*80,s['offset'],s['bytes'],bytes.fromhex(s['sha256']),*s['bounds'])
    header=bytearray(4096);struct.pack_into('<8sIIQQ16s64s32s',header,0,b'NXMRPK02',2,region,version,at,local.identity(name),local.name_bytes(name),hashlib.sha256(directory).digest());header[256:288]=hashlib.sha256(header[:256]).digest()
    # Build-time packaging streams public files as well; no whole-container read.
    with output.open('wb') as out,spatial.open('rb') as pages,search.open('rb') as names:
        out.write(header);out.write(directory)
        for i,s in enumerate(segments):
            if i==66:
                payload=Path(routing).read_bytes();assert hashlib.sha256(payload).hexdigest()==s['sha256'];out.write(payload);out.write(bytes((-len(payload))%512));continue
            src=pages if i<65 else names;src.seek(profile['pages'][i]['offset'] if i<65 else 0);left=s['bytes'];h=hashlib.sha256()
            while left:
                b=src.read(min(left,65536));assert b;h.update(b);out.write(b);left-=len(b)
            assert h.hexdigest()==s['sha256'];out.write(bytes((-s['bytes'])%512))
    assert output.stat().st_size==4096+at
    return dict(bytes=4096+at,body_bytes=at,largest_page=max(s['bytes'] for s in segments),directory_sha256=hashlib.sha256(directory).hexdigest(),segments=len(segments))

def initialize(stage,catalog,*,address_index=None,routing=None):
    assert (stage/'.disposable-build').is_file() and not (stage/'maps.img').is_symlink()
    spatial=stage/'spatial';profile=json.loads((spatial/'Liechtenstein-profile.json').read_text());dest=stage/'local-packs'
    names=spatial/'Liechtenstein.nxsearch'
    if address_index is not None:
        import shutil
        from struct import unpack_from
        source=Path(address_index).resolve();assert source.is_relative_to(Path(__file__).resolve().parents[2]/'build') and not source.is_symlink()
        raw=source.read_bytes();assert raw[:8]==b'NXADDR01' and len(raw)<=local.LIMIT
        schema,count,pages,record,page_bytes,header=unpack_from('<6I',raw,8)
        assert schema==1 and 0<count<=30720 and pages==(count+63)//64 and record==256 and page_bytes==16384 and header==32768 and len(raw)==header+pages*page_bytes
        names=spatial/'Addresses.nxsearch';shutil.copyfile(source,names)
        profile['search']=dict(bytes=len(raw),records=count,sha256=hashlib.sha256(raw).hexdigest(),header_sha256=hashlib.sha256(raw[:header]).hexdigest())
        catalog['address_search']=dict(profile['search'],pages=pages,page_bytes=page_bytes,input_path=str(source))
    if routing is not None:catalog['walking']=dict(bytes=Path(routing).stat().st_size,sha256=hashlib.sha256(Path(routing).read_bytes()).hexdigest(),input_path=str(Path(routing).resolve()))
    descriptions=[]
    for v in (1,2):descriptions.append(package(spatial/'Liechtenstein.nxmap',names,profile,'Local Liechtenstein',3,v,dest/f'liechtenstein-paged-v{v}.nxregion',routing=routing))
    with (stage/'maps.img').open('r+b') as f:f.truncate(DISK_BYTES);f.flush();os.fsync(f.fileno())
    catalog.update(pack_bytes=DISK_BYTES,large_import=True,large_sources=descriptions)
    h=hashlib.sha256()
    with (stage/'maps.img').open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    catalog['pack_sha256']=h.hexdigest();(stage/'map-pack.json').write_text(json.dumps(catalog,indent=2)+'\n')
    return catalog
