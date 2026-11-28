#!/usr/bin/env python3
"""Independent full-region path oracle and bounded paged guest-code checks."""
import argparse,hashlib,heapq,importlib.util,json,math,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class Graph:
 def __init__(self,path):
  self.raw=path.read_bytes();v=struct.unpack_from('<10IQ',self.raw,8);self.n,self.m,self.names=v[1:4];self.np,self.ap=v[6:8];self.bounds=struct.unpack_from('<4d',self.raw,56)
  self.nodes=[struct.unpack_from('<ffII',self.raw,16384+i*16) for i in range(self.n)];self.arcs=[struct.unpack_from('<4I',self.raw,16384*(1+self.np)+i*16) for i in range(self.m)]
 def oracle(self,a,b):
  if any(p[0]<self.bounds[0] or p[0]>self.bounds[2] or p[1]<self.bounds[1] or p[1]>self.bounds[3] for p in (a,b)):return 8,None
  snap=lambda p:min(range(self.n),key=lambda i:(self.nodes[i][0]-p[0])**2+(self.nodes[i][1]-p[1])**2)
  a,b=[tuple(struct.unpack('<ff',struct.pack('<ff',*p))) for p in (a,b)]
  start,end=snap(a),snap(b)
  if any(math.hypot(self.nodes[i][0]-p[0],self.nodes[i][1]-p[1])*75600>100 for i,p in ((start,a),(end,b))):return 4,None
  dist={start:0};q=[(0,start)]
  while q:
   cost,node=heapq.heappop(q)
   if cost!=dist[node]:continue
   if node==end:return 2,cost
   _,_,at,n=self.nodes[node]
   for to,cm,_,_ in self.arcs[at:at+n]:
    d=cost+cm
    if d<dist.get(to,math.inf):dist[to]=d;heapq.heappush(q,(d,to))
  return 3,None

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--graph',type=Path,required=True);p.add_argument('--package',type=Path,required=True);a=p.parse_args();out=ROOT/'build/maps-region-routing-data';out.mkdir(exist_ok=True)
 exe=out/'paged-test';subprocess.run(['clang','-O1','-g','-fsanitize=address,undefined',str(ROOT/'tests/maps_walk_paged_test.c'),str(ROOT/'experiments/comaps-native/hash.c'),'-o',str(exe)],check=True)
 g=Graph(a.graph);samples=[]
 pairs=[('vaduz',(-.0308397,-.0288312),(-.0328922,-.0350426)),('north',(-.0308397,-.0288312),(-.030004637,.117012098)),('whole-region',(-.030004637,.117012098),(-.047499437,-.133334473)),('reverse',(-.047499437,-.133334473),(-.030004637,.117012098)),('outside',(-.0308397,-.0288312),(.12,.2))]
 for label,start,end in pairs:
  result=subprocess.check_output([str(exe),str(a.graph.resolve()),*map(str,(*start,*end))],text=True);r=json.loads(result.splitlines()[0]);status,cm=g.oracle(start,end);assert r['status']==status,(label,r,status)
  if status==2:assert r['cm']==cm and r['reads']<2000 and r['evictions']>0
  assert r['cache_bytes']==1048576 and r['job_bytes']==4451416
  samples.append(dict(label=label,start=start,end=end,reference_cm=cm,native=r));print(label,result.splitlines()[0],flush=True)
 assert samples[2]['native']['visited']>65536 and samples[2]['native']['cm']>2000000
 # The actual extractor's policy supplies a separate crossing and a private way.
 spec=importlib.util.spec_from_file_location('walk_index',ROOT/'experiments/comaps-native/walk_index.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
 spec=importlib.util.spec_from_file_location('walk_pages',ROOT/'experiments/comaps-native/walk_pages.py');wp=importlib.util.module_from_spec(spec);spec.loader.exec_module(wp)
 y=math.degrees(math.asinh(math.tan(math.radians(47.1))));nodes={1:(9.5,47.1),2:(9.501,47.1),3:(9.502,47.1),4:(9.501,47.1),5:(9.501,47.101)}
 ways=[(1,[1,2,3],dict(highway='footway',name='Public path',**{'oneway:foot':'yes'})),(2,[4,5],dict(highway='footway',name='Bridge')),(3,[3,5],dict(highway='footway',access='private'))]
 order,arcs,names=w.graph(nodes,ways,named=True);tiny=out/'disconnected.nxwalk';wp.package(nodes,order,arcs,names,dict(origin=[9.5,y],bounds=[9.49,y-.02,9.51,y+.02]),tiny)
 for start,end in [((.002,0),(0,0)),((0,0),(.001,math.degrees(math.asinh(math.tan(math.radians(47.101))))-y))]:
  r=json.loads(subprocess.check_output([str(exe),str(tiny),*map(str,(*start,*end))],text=True).splitlines()[0]);assert r['status']==3,r
 iexe=out/'import-test';subprocess.run(['clang','-O1','-g','-fsanitize=address,undefined',str(ROOT/'tests/maps_large_store_test.c'),str(ROOT/'experiments/comaps-native/hash.c'),'-o',str(iexe)],check=True)
 imported=subprocess.check_output([str(iexe),str(a.package.resolve())],text=True);print(imported,end='')
 report=dict(passed=True,graph_sha256=hashlib.sha256(g.raw).hexdigest(),nodes=g.n,arcs=g.m,cache_payload_bytes=1048576,paged_job_bytes=4451416,samples=samples,import_check=imported.strip(),checks=['independent Dijkstra costs over the entire imported extent','bounded cache, real evictions and 128-settlement yielding','one-way, private exclusion and disconnected bridge topology','cancel after I/O and corrupt page rejection','canonical metadata and durable import crash cuts'])
 (out/'host-validation.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
