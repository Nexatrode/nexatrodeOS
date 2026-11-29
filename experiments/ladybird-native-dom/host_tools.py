#!/usr/bin/env python3
"""Build the matching host-only generator; no guest POSIX runtime is added."""
import os
import subprocess
import hashlib
from pathlib import Path
from generate import ROOT, STAGE

def main():
    assert (STAGE / '.disposable-build').is_file()
    # CMake checks PSL even for tools-only builds. Require the recorded public
    # input locally and turn downloads OFF; no mutable network input on rebuild.
    psl = STAGE / 'caches/PublicSuffix/public_suffix_list.dat'
    assert psl.is_file(), f'Provide public PSL input at {psl}'
    assert hashlib.sha256(psl.read_bytes()).hexdigest() == '92bb44fa2f00c134a669a60afaaace0ba2a60910e961192674baee810a3dd464'
    deps = Path.home() / 'github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic'
    env = dict(os.environ, PKG_CONFIG_PATH=str(deps / 'lib/pkgconfig'))
    command = ['cmake', '-S', str(STAGE / 'source'), '-B', str(STAGE / 'host-tools'), '-G', 'Ninja',
        '-DLAGOM_TOOLS_ONLY=ON', '-DENABLE_GUI_TARGETS=OFF', '-DBUILD_TESTING=OFF',
        '-DENABLE_CLANG_PLUGINS=OFF', '-DENABLE_LAGOM_CCACHE=OFF', '-DENABLE_NETWORK_DOWNLOADS=OFF',
        '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_C_COMPILER=/opt/homebrew/opt/llvm/bin/clang',
        '-DCMAKE_CXX_COMPILER=/opt/homebrew/opt/llvm/bin/clang++', f'-DCMAKE_PREFIX_PATH={deps}',
        f'-DCMAKE_INSTALL_PREFIX={STAGE / "host-install"}']
    with (STAGE / 'host-configure.log').open('w') as log:
        subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    with (STAGE / 'host-build.log').open('w') as log:
        subprocess.run(['cmake', '--build', str(STAGE / 'host-tools'), '--target', 'BindingsGenerator', '-j', '3'],
                       env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    print('PASS pinned host BindingsGenerator')

if __name__ == '__main__':
    main()
