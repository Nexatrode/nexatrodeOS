#!/usr/bin/env python3
"""Compile real upstream DOM units against the native, capability-free ABI."""
import argparse
import concurrent.futures
import json
import subprocess
from pathlib import Path
from generate import ROOT, STAGE

def flags():
    command = json.loads((ROOT / 'build/ladybird-native-vm/support-objects/vm_probe.cpp.command.json').read_text())
    args = command[1:command.index('-c')]
    # Native platform/GC overrides must precede upstream includes.
    return ['-I', str(STAGE / 'overlay'), '-I', str(ROOT / 'build/ladybird-native/overlay'),
            '-I', str(STAGE / 'generated'), '-I', str(ROOT / 'build/ladybird-native-web/generated'), '-I', str(STAGE / 'source'),
            '-I', str(STAGE / 'source/Libraries'), *args,
            '-I', str(Path.home() / 'github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic/include/skia')]

def compile_one(name):
    out = STAGE / 'objects' / name.replace('/', '_')
    out.parent.mkdir(exist_ok=True)
    source = (STAGE / 'generated/LibWeb' / name.removeprefix('generated/')) if name.startswith('generated/') else STAGE / 'source/Libraries/LibWeb' / name
    command = ['/opt/homebrew/opt/llvm/bin/clang++', *flags(), '-c',
               str(source), '-o', str(out) + '.o']
    Path(str(out) + '.command.json').write_text(json.dumps(command, indent=2) + '\n')
    with Path(str(out) + '.log').open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    print(('PASS ' if result.returncode == 0 else 'FAIL ') + name, flush=True)
    return result.returncode

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('sources', nargs='*', default=['DOM/Node.cpp', 'DOM/Document.cpp',
                    'DOM/Element.cpp', 'DOM/EventTarget.cpp', 'Bindings/PlatformObject.cpp'])
    args = ap.parse_args()
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(compile_one, args.sources))
    raise SystemExit(any(results))

if __name__ == '__main__':
    main()
