#!/usr/bin/env python3
"""Incrementally compile actual native Document dependencies with strict logs."""
import concurrent.futures,json,hashlib,subprocess,sys,functools
from pathlib import Path
from prepare import ROOT,HERE,STAGE
from toolchain import manifest_tool
TOOLCHAIN_MANIFEST=ROOT/'build/ladybird-native-css/build.json'
def flags():
    command=json.loads((ROOT/'build/ladybird-native-page/runtime-objects/Page.command.json').read_text())
    args=command[1:command.index('-c')]
    args=[s.replace(str(ROOT/'build/ladybird-native-page'),str(STAGE)) for s in args]
    return ['-I',str(HERE),*args]
def source(name):
    if name.startswith('native/'):return HERE/name.removeprefix('native/')
    if name.startswith('generated/'):return STAGE/'generated'/name.removeprefix('generated/')
    if name.startswith('profile/'):return STAGE/name
    return STAGE/'source/Libraries'/name
@functools.lru_cache(maxsize=1)
def headers_hash():
    h=hashlib.sha256()
    for directory in (STAGE/'source',STAGE/'generated',STAGE/'support',HERE):
        for p in sorted(directory.rglob('*.h')):h.update(str(p).encode());h.update(p.read_bytes())
    return h.digest()
def compile_one(name):
    p=source(name);target=STAGE/'objects'/(name.replace('/','_')+'.o');target.parent.mkdir(exist_ok=True)
    command=[str(manifest_tool(TOOLCHAIN_MANIFEST,'clang++')),*flags(),'-c',str(p),'-o',str(target)]
    target.with_suffix('.command.json').write_text(json.dumps(command,indent=2)+'\n')
    fingerprint=hashlib.sha256(p.read_bytes()+json.dumps(command).encode()+headers_hash()).hexdigest()
    stamp=target.with_suffix('.sha256')
    if target.exists() and stamp.exists() and stamp.read_text()==fingerprint:return str(target)
    with target.with_suffix('.log').open('w') as out:r=subprocess.run(command,stdout=out,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError(name+'\n'+target.with_suffix('.log').read_text()[-4000:])
    stamp.write_text(fingerprint);print('Built '+name,flush=True);return str(target)
def main():
    names=sys.argv[1:] or ['native/native_fonts.cpp','LibWeb/CSS/StyleComputer.cpp','LibWeb/CSS/FontComputer.cpp','LibWeb/CSS/FontFaceSet.cpp','LibWeb/CSS/StyleScope.cpp','LibWeb/DOM/EditingHostManager.cpp']
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(compile_one,names))
    (STAGE/'last-objects.json').write_text(json.dumps(objects,indent=2)+'\n')
if __name__=='__main__':main()
