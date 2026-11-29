"""Include header contents and toolchain identity in native object cache keys."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def header_inputs(stage):
    base=ROOT/'build/ladybird-native'
    paths=[stage/'port',stage/'generated',stage/'llvm-abi',stage/'locale-cxx',stage/'dependencies',ROOT/'experiments/ladybird-native',
           base/'overlay',base/'generated',base/'cxx',base/'deps',ROOT/'build/netsurf-native/sysroot/include',
           Path('/opt/homebrew/opt/llvm/include/c++/v1'),Path.home()/'github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic/include']
    m=json.loads((base/'build.json').read_text())
    paths += [Path(p).parent.parent/'include' for p in m['runtime_inputs'] if p.endswith('/lib/libmicrokit.a')]
    result={}
    for d in paths:
        assert d.is_dir(),d
        rows=[(str(p.relative_to(d)),sha(p)) for p in sorted(d.rglob('*')) if p.is_file() and (p.suffix in ('.h','.hpp','.inc','.def','.in') or not p.suffix)]
        result[str(d)]=hashlib.sha256(json.dumps(rows).encode()).hexdigest()
    result['clang++']=sha(Path('/opt/homebrew/opt/llvm/bin/clang++'))
    return result
