#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Public OSM walking graph. Original node IDs define connectivity, never XY crossings.
Conservative preview subset; not the full CoMaps routing engine. Host pyosmium only.
"""
import argparse,hashlib,json,math,struct
from pathlib import Path
ALLOWED={'footway','pedestrian','path','steps','living_street','residential','service','unclassified','tertiary','tertiary_link','secondary','secondary_link','primary','track','road'}
YES={'yes','designated','permissive','official'}
def access(t):
 if any(k in t for k in ('foot:conditional','access:conditional','oneway:foot:conditional','foot:forward','foot:backward','foot:lanes')):return False
 if t.get('foot',t.get('access','yes')) not in YES:return False
 return not(t.get('smoothness')=='impassable' or t.get('ford') in ('yes','stepping_stones') or t.get('sac_scale','hiking') not in ('hiking','mountain_hiking') or t.get('construction') or t.get('proposed') or t.get('area')=='yes' or t.get('indoor')=='yes')
def eligible(t):
 h=t.get('highway','')
 return access(t) and (h in ALLOWED or (h in ('cycleway','bridleway','trunk','trunk_link','primary_link') and t.get('foot') in YES)) and t.get('oneway:foot','no') in ('no','yes','1','true','-1')
def blocked(t):
 return not access(t) or (bool(t.get('barrier')) and t.get('barrier') not in ('bollard','kerb','entrance') and t.get('foot') not in YES) or t.get('locked')=='yes'
def metres(a,b):
 x1,y1,x2,y2=map(math.radians,(a[0],a[1],b[0],b[1]));q=math.sin((y2-y1)/2)**2+math.cos(y1)*math.cos(y2)*math.sin((x2-x1)/2)**2
 return 6371000*2*math.asin(math.sqrt(min(1,q)))
def graph(nodes,ways,blocked_nodes=(),excluded_ways=(),*,named=False):
 banned=set(blocked_nodes);excluded=set(excluded_ways);edges={};used=set()
 for wid,ids,tags in ways:
  if wid in excluded or not eligible(tags):continue
  direction=tags.get('oneway:foot','no')
  name=''.join(c for c in tags.get('name',tags.get('ref','Steps' if tags.get('highway')=='steps' else '')) if ord(c)>=32 and ord(c)!=127).encode('utf8')[:63].decode('utf8','ignore')
  for a,b in zip(ids,ids[1:]):
   if a==b or a in banned or b in banned or a not in nodes or b not in nodes:continue
   cost=max(1,math.ceil(metres(nodes[a],nodes[b])*100))
   if cost>500000:continue
   used.update((a,b))
   if direction!='-1':edges[a,b]=min((cost,name),edges.get((a,b),(cost,name)))
   if direction not in ('yes','1','true'):edges[b,a]=min((cost,name),edges.get((b,a),(cost,name)))
 order=sorted(used);index={n:i for i,n in enumerate(order)};arcs=[[] for _ in order];names=[[] for _ in order]
 for (a,b),(cost,name) in sorted(edges.items()):arcs[index[a]].append((index[b],cost));names[index[a]].append(name)
 return (order,arcs,names) if named else (order,arcs)

def write(nodes,order,arcs,origin,path,arc_names=None):
 assert 1<len(order)<=65536 and sum(map(len,arcs))<=196608,'split walking region: fixed graph capacity exceeded'
 header=bytearray(128);struct.pack_into('<8s6I',header,0,b'NXWALK01',2 if arc_names is not None else 1,len(order),sum(map(len,arcs)),16,8,128)
 records=bytearray();at=0
 for n,links in zip(order,arcs):
  lon,lat=nodes[n];y=math.degrees(math.asinh(math.tan(math.radians(lat))))
  records+=struct.pack('<ffII',lon-origin[0],y-origin[1],at,len(links));at+=len(links)
 suffix=b'';name_count=0
 if arc_names is not None:
  assert len(arc_names)==len(arcs) and all(len(a)==len(b) for a,b in zip(arc_names,arcs))
  names=sorted(set(n for group in arc_names for n in group));name_count=len(names);assert 0<name_count<=4096 and all(len(n.encode('utf8'))<64 for n in names)
  ids={n:i for i,n in enumerate(names)};struct.pack_into('<II',header,32,name_count,64)
  suffix=b''.join(struct.pack('<I',ids[n]) for group in arc_names for n in group)+b''.join(n.encode('utf8').ljust(64,b'\0') for n in names)
 payload=header+records+b''.join(struct.pack('<II',*edge) for links in arcs for edge in links)+suffix;assert len(payload)<=3*1024*1024
 path.write_bytes(payload)
 return dict(bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest(),nodes=len(order),arcs=at,names=name_count,format_version=2 if arc_names is not None else 1)

def extract(source,bounds):
 import osmium
 nodes={};ways=[];barriers=set();excluded=set()
 class Reader(osmium.SimpleHandler):
  def node(self,n):
   if bounds[0]<=n.location.lon<=bounds[2] and bounds[1]<=n.location.lat<=bounds[3]:nodes[n.id]=(n.location.lon,n.location.lat)
   if blocked(dict(n.tags)):barriers.add(n.id)
  def way(self,w):
   t=dict(w.tags)
   if eligible(t):ways.append((w.id,[n.ref for n in w.nodes],t))
  def relation(self,r):
   t=dict(r.tags)
   if t.get('type')=='restriction' and any(k.startswith('restriction:foot') for k in t):
    excluded.update(m.ref for m in r.members if m.type=='w')
 Reader().apply_file(str(source));return nodes,ways,barriers,excluded

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--profile',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--legacy',action='store_true',help='reproduce the original unnamed version-one graph');p.add_argument('--full-region',action='store_true',help='paged graph covering the entire imported profile bounds');a=p.parse_args()
 assert not(a.legacy and a.full_region)
 pin=json.loads((Path(__file__).parent/'address-source.json').read_text());assert hashlib.sha256(a.source.read_bytes()).hexdigest()==pin['sha256']
 profile=json.loads(a.profile.read_text());bounds=[9.48,47.10,9.56,47.20] # Vaduz/Schaan local preview region; explicit map boundary.
 if a.full_region:
  b=profile['bounds'];bounds=[b[0],math.degrees(math.atan(math.sinh(math.radians(b[1])))),b[2],math.degrees(math.atan(math.sinh(math.radians(b[3]))))]
 nodes,ways,barriers,excluded=extract(a.source,bounds);order,arcs,names=graph(nodes,ways,barriers,excluded,named=True)
 if a.full_region:
  from walk_pages import package
  info=package(nodes,order,arcs,names,profile,a.output)
 else:info=write(nodes,order,arcs,profile['origin'],a.output,None if a.legacy else names)
 info.update(source=pin['source'],source_sha256=pin['sha256'],bounds_lon_lat=bounds,origin=profile['origin'],license=pin['license'],attribution=pin['attribution'],policy='walk-preview-v1',barrier_nodes=len(barriers),excluded_restriction_ways=len(excluded))
 a.output.with_suffix('.json').write_text(json.dumps(info,indent=2)+'\n');a.output.with_suffix('.nodes.json').write_text(json.dumps(dict(ids=order,coordinates=[nodes[n] for n in order]))+'\n');print(json.dumps(info,indent=2))
if __name__=='__main__':main()
