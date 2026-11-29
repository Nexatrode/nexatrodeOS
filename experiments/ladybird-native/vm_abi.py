#!/usr/bin/env python3
"""Fetch only hash-pinned LLVM RTTI implementation files, never a host binary."""
import hashlib,json,urllib.request
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    stage=HERE.parents[1]/'build/ladybird-native-vm/llvm-abi';stage.mkdir(exist_ok=True)
    sources=json.loads((HERE/'llvm_abi_sources.json').read_text())
    for name,item in sources.items():
        p=stage/name
        if not p.exists():
            assert item['url'].startswith('https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-23.1.6/')
            with urllib.request.urlopen(item['url'],timeout=30) as r:data=r.read()
            assert hashlib.sha256(data).hexdigest()==item['sha256'];p.write_bytes(data)
        assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256'],p
    (stage/'sources.json').write_text(json.dumps(sources,indent=2)+'\n')
    print('PASS hash-pinned LLVM RTTI sources')
if __name__=='__main__':main()
