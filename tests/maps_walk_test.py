#!/usr/bin/env python3
"""Independent heapq oracle, OSM access/connectivity policy and native sanitizer tests."""
import argparse,heapq,importlib.util,json,math,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('walk_index',ROOT/'experiments/comaps-native/walk_index.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
def oracle(path,a,b):
 raw=path.read_bytes();_,n,m,*_=struct.unpack_from('<6I',raw,8);nodes=[struct.unpack_from('<ffII',raw,128+i*16) for i in range(n)];arcs=[struct.unpack_from('<II',raw,128+n*16+i*8) for i in range(m)]
 snap=lambda p:min(range(n),key=lambda i:(nodes[i][0]-p[0])**2+(nodes[i][1]-p[1])**2)
 start,end=snap(a),snap(b);distance={start:0};queue=[(0,start)]
 while queue:
  cost,node=heapq.heappop(queue)
  if cost!=distance[node]:continue
  if node==end:return cost,start,end
  _,_,at,count=nodes[node]
  for to,cm in arcs[at:at+count]:
   d=cost+cm
   if d<distance.get(to,math.inf):distance[to]=d;heapq.heappush(queue,(d,to))
 return None,start,end

def policy_tests():
 assert w.eligible({'highway':'residential','oneway':'yes'})
 assert not w.eligible({'highway':'residential','foot':'no'})
 assert not w.eligible({'highway':'footway','access':'private'})
 assert w.eligible({'highway':'footway','access':'private','foot':'yes'})
 for t in ({'foot:conditional':'yes @ (Mo-Fr)'},{'access:conditional':'no @ (sunset-sunrise)'},{'foot:forward':'no'},{'highway':'motorway'},{'indoor':'yes'}):assert not w.eligible(dict(highway='footway',**{k:v for k,v in t.items() if k!='highway'}) if 'highway' not in t else t)
 assert w.blocked({'barrier':'gate','locked':'yes'}) and w.blocked({'barrier':'wall'})
 assert not w.blocked({'barrier':'bollard'})
 nodes={1:(9.5,47.1),2:(9.501,47.1),3:(9.502,47.1),4:(9.501,47.1),5:(9.501,47.101)}
 ways=[(1,[1,2,3],{'highway':'footway','oneway':'yes'}),(2,[4,5],{'highway':'footway'})]
 ids,arcs=w.graph(nodes,ways);assert sum(map(len,arcs))==6 # car one-way does not constrain walking
 assert not any(ids[to] in (4,5) for to,_ in arcs[ids.index(2)])
 ids,arcs=w.graph(nodes,[(1,[1,2,3],{'highway':'footway','oneway:foot':'yes'})]);assert sum(map(len,arcs))==2 and not arcs[ids.index(3)]
 ids,arcs=w.graph(nodes,ways,blocked_nodes=[2]);assert ids==[4,5]
 ids,arcs=w.graph(nodes,ways,excluded_ways=[1]);assert ids==[4,5]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--graph',type=Path,required=True);p.add_argument('--package',type=Path);a=p.parse_args();policy_tests();out=ROOT/'build/maps-walk-data/host-tests';out.mkdir(parents=True,exist_ok=True)
 exe=out/'walk-test';subprocess.run(['clang','-O1','-g','-fsanitize=address,undefined',str(ROOT/'tests/maps_walk_test.c'),'-o',str(exe)],check=True)
 samples=[]
 for start,end in [((-.0308397,-.0288312),(-.0328922,-.0350426)),((-.0308397,-.0288312),(-.0414708,-.0146534)),((-.0308397,-.0288312),(-.0308397,-.0288312))]:
  ref,s,t=oracle(a.graph,start,end);r=subprocess.check_output([str(exe),str(a.graph.resolve()),*map(str,(*start,*end))],text=True);measured=json.loads(r.splitlines()[0]);assert measured['start']==s and measured['end']==t
  assert (measured['status']==2 and measured['cm']==ref) if ref is not None else measured['status']==3
  samples.append(dict(start=start,end=end,reference_cm=ref,native=measured));print(r,end='')
 import_check=None
 if a.package:
  iexe=out/'import-test';subprocess.run(['clang','-O1','-g','-fsanitize=address,undefined',str(ROOT/'tests/maps_large_store_test.c'),str(ROOT/'experiments/comaps-native/hash.c'),'-o',str(iexe)],check=True);import_check=subprocess.check_output([str(iexe),str(a.package.resolve())],text=True);print(import_check,end='')
 (out/'validation.json').write_text(json.dumps(dict(passed=True,import_check=import_check,policy='original OSM node connectivity; conservative foot access and barriers; pedestrian direction',samples=samples),indent=2)+'\n')
if __name__=='__main__':main()
