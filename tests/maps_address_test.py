#!/usr/bin/env python3
"""Real pinned address dataset and actual native query/import implementations."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--package',type=Path,required=True);a=p.parse_args()
 pin=json.loads((ROOT/'experiments/comaps-native/address-source.json').read_text());assert hashlib.sha256(a.index.read_bytes()).hexdigest()==pin['index_sha256']
 out=ROOT/'build/maps-city-data/host-tests';out.mkdir(parents=True,exist_ok=True);checks=[]
 for name,arg in [('maps_address_test',a.index),('maps_address_worker_test',a.index),('maps_large_store_test',a.package)]:
  exe=out/name;subprocess.run(['clang','-O1','-g','-fsanitize=address,undefined',str(ROOT/'tests'/(name+'.c')),str(ROOT/'experiments/comaps-native/hash.c'),'-o',str(exe)],check=True)
  result=subprocess.run([str(exe),str(arg.resolve())],capture_output=True,text=True,check=True);print(result.stdout,end='');checks.append(dict(name=name,output=result.stdout))
 (out/'validation.json').write_text(json.dumps(dict(passed=True,index_sha256=pin['index_sha256'],package_sha256=hashlib.sha256(a.package.read_bytes()).hexdigest(),checks=checks),indent=2)+'\n')
if __name__=='__main__':main()
