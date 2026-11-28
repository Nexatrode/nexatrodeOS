#!/usr/bin/env python3
"""Named graph extraction policy and independent route/instruction validation."""
import argparse, hashlib, importlib.util, json, struct, subprocess
from pathlib import Path
from maps_walk_test import oracle, policy_tests
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--graph',type=Path,required=True);a=p.parse_args();policy_tests()
 spec=importlib.util.spec_from_file_location('walk_index',ROOT/'experiments/comaps-native/walk_index.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
 nodes={1:(9.5,47.1),2:(9.501,47.1),3:(9.502,47.1)}
 _,arcs,names=w.graph(nodes,[(1,[1,2],dict(highway='footway',name='Public path')),(2,[2,3],dict(highway='footway',access='private',name='Private'))],named=True)
 assert len(arcs)==2 and all(n=='Public path' for row in names for n in row)
 out=ROOT/'build/maps-directions-data';out.mkdir(exist_ok=True)
 exe=out/'directions-test';subprocess.run(['clang','-O1','-g','-fsanitize=address,undefined',str(ROOT/'tests/maps_directions_test.c'),'-o',str(exe)],check=True)
 text=subprocess.check_output([str(exe),str(a.graph.resolve())],text=True);print(text,end='');r=json.loads(text.splitlines()[-1])
 raw=a.graph.read_bytes();v,n,m,_,_,_=struct.unpack_from('<6I',raw,8);assert v==2
 base=128+n*16;arcs=[struct.unpack_from('<II',raw,base+i*8) for i in range(m)];ids=struct.unpack_from('<'+str(m)+'I',raw,base+m*8);table=base+m*12
 vertices=[struct.unpack_from('<ffII',raw,128+i*16) for i in range(n)];path=r['path'];costs=[];labels=[]
 for start,end in zip(path,path[1:]):
  _,_,at,count=vertices[start];edge=min((i for i in range(at,at+count) if arcs[i][0]==end),key=lambda i:arcs[i][1]);costs.append(arcs[edge][1]);labels.append(raw[table+ids[edge]*64:table+(ids[edge]+1)*64].split(b'\0')[0].decode('utf8') or 'Unnamed path')
 reference,start,end=oracle(a.graph,(-.0308397,-.0288312),(-.0328922,-.0350426));assert r['cm']==reference==sum(costs)==62551 and (path[0],path[-1])==(start,end)
 at=0
 for i,d in enumerate(r['directions']):
  assert d['first']==at and d['last']>=at;assert d['cm']==sum(costs[d['first']:d['last']]);assert all(n==d['name'] for n in labels[d['first']:d['last']]);at=d['last']
  if i+1==len(r['directions']):assert d['kind']==5 and d['cm']==0 and at==len(path)-1
 assert any(d['name']!='Unnamed path' and d['kind']!=5 for d in r['directions'])
 report=dict(passed=True,graph_sha256=hashlib.sha256(raw).hexdigest(),sample=r,checks=['ASan/UBSan turns, named distances, disconnected bridge, malformed names and capacity','private paths excluded by extraction policy','independent Dijkstra cost and every named direction covers exact consecutive graph arcs'])
 (out/'host-validation.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
