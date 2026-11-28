#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fixed-size, independently hashed walking pages; host exporter only."""
import hashlib,math,struct
PAGE=16384;MAX_PAGES=504;MAX_NODES=131072;MAX_ARCS=262144;MAX_NAMES=4096

def package(nodes,order,arcs,arc_names,profile,path):
    origin=profile['origin'];bounds=[profile['bounds'][i]-origin[i%2] for i in range(4)]
    points=[(nodes[n][0]-origin[0],math.degrees(math.asinh(math.tan(math.radians(nodes[n][1]))))-origin[1]) for n in order]
    def key(i):
        x,y=points[i];x=max(0,min(65535,round((x-bounds[0])/(bounds[2]-bounds[0])*65535)));y=max(0,min(65535,round((y-bounds[1])/(bounds[3]-bounds[1])*65535)))
        return sum(((x>>b)&1)<<(2*b) | ((y>>b)&1)<<(2*b+1) for b in range(16))
    spatial=sorted(range(len(order)),key=lambda i:(key(i),order[i]));remap={old:new for new,old in enumerate(spatial)}
    names=sorted(set(n for group in arc_names for n in group));ids={n:i for i,n in enumerate(names)};n=len(order);m=sum(map(len,arcs));assert 1<n<=MAX_NODES and 0<m<=MAX_ARCS and 0<len(names)<=MAX_NAMES
    vertices=bytearray();edges=bytearray();at=0
    for i in spatial:
        x,y=points[i];vertices+=struct.pack('<ffII',x,y,at,len(arcs[i]));at+=len(arcs[i])
        for (to,cm),name in zip(arcs[i],arc_names[i]):edges+=struct.pack('<4I',remap[to],cm,ids[name],0)
    def pages(raw):return bytes(raw)+bytes((-len(raw))%PAGE)
    sections=[pages(vertices),pages(edges),pages(b''.join(n.encode('utf8').ljust(64,b'\0') for n in names))];np,ap,sp=[len(s)//PAGE for s in sections];count=np+ap+sp;assert count<=MAX_PAGES
    header=bytearray(PAGE);struct.pack_into('<8s10IQ4d2d64s',header,0,b'NXWPG001',1,n,m,len(names),PAGE,count,np,ap,sp,0,(count+1)*PAGE,*bounds,*origin,b'Liechtenstein')
    payload=b''.join(sections)
    for i in range(count):header[256+i*32:288+i*32]=hashlib.sha256(payload[i*PAGE:(i+1)*PAGE]).digest()
    path.write_bytes(header+payload)
    return dict(bytes=path.stat().st_size,sha256=hashlib.sha256(header+payload).hexdigest(),header_sha256=hashlib.sha256(header).hexdigest(),nodes=n,arcs=m,names=len(names),format='NXWPG001',page_bytes=PAGE,pages=count,node_pages=np,arc_pages=ap,name_pages=sp,coverage='full imported Liechtenstein bounds; supported OSM paths only',bounds_local=bounds,origin=origin)
