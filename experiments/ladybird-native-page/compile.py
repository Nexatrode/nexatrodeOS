#!/usr/bin/env python3
"""Compile the next native Page/Document dependency boundary."""
import concurrent.futures
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from prepare import ROOT,STAGE,HERE
def flags():
    previous=ROOT/'experiments/ladybird-native-dom'
    sys.path.insert(0,str(previous))
    spec=importlib.util.spec_from_file_location('dom_compile',previous/'compile.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return ['-I',str(STAGE/'support'),'-I',str(ROOT/'build/ladybird-native/overlay'),'-I',str(STAGE/'generated'),'-I',str(STAGE/'source'),
            '-I',str(STAGE/'source/Libraries'),*mod.flags()]
def compile_one(name):
    objects=STAGE/'objects';objects.mkdir(exist_ok=True)
    p=STAGE/'source/Libraries/LibWeb'/name
    output=objects/(name.replace('/','_')+'.o')
    command=['/opt/homebrew/opt/llvm/bin/clang++',*flags(),'-c',str(p),'-o',str(output)]
    output.with_suffix('.command.json').write_text(json.dumps(command,indent=2)+'\n')
    with output.with_suffix('.log').open('w') as out:r=subprocess.run(command,stdout=out,stderr=subprocess.STDOUT)
    print(('PASS ' if not r.returncode else 'FAIL ')+name,flush=True)
    return r.returncode
def main():
    names=sys.argv[1:] or ['Page/Page.cpp','DOM/Document.cpp','HTML/EventLoop/EventLoop.cpp']
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(compile_one,names))
    raise SystemExit(any(results))
if __name__=='__main__':main()
