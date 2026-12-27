#!/usr/bin/env python3
"""Build the matching host-only generator; no guest POSIX runtime is added."""
import os
import shlex
import shutil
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
    # Lagom's tools-only target does not build LibGfx or LibCrypto. Keep their
    # optional host packages from blocking BindingsGenerator configuration.
    host_source = STAGE / 'host-source'
    if host_source.exists():
        shutil.rmtree(host_source)
    shutil.copytree(STAGE / 'source', host_source)
    deps_cmake = host_source / 'Meta/CMake/check_for_dependencies.cmake'
    deps_text = deps_cmake.read_text()
    for line in ('pkg_check_modules(WOFF2 REQUIRED IMPORTED_TARGET libwoff2dec)',
                 'pkg_check_modules(libtommath REQUIRED IMPORTED_TARGET libtommath)'):
        block = f'if (NOT LAGOM_TOOLS_ONLY)\n    {line}\nendif()'
        if block not in deps_text:
            assert deps_text.count(line) == 1, line
            deps_text = deps_text.replace(line, block)
    deps_cmake.write_text(deps_text)

    # Homebrew Clang can retain a Command Line Tools SDK path after Xcode is
    # selected. Pin both CMake and Rust's compiler/linker commands to xcrun's
    # active SDK instead of relying on that stale default.
    sdk = subprocess.check_output(['xcrun', '--sdk', 'macosx', '--show-sdk-path'], text=True).strip()
    toolchain = STAGE / 'host-toolchain'
    toolchain.mkdir(exist_ok=True)
    compilers = {}
    for name, executable in (('clang', '/opt/homebrew/opt/llvm/bin/clang'),
                             ('clang++', '/opt/homebrew/opt/llvm/bin/clang++')):
        wrapper = toolchain / name
        wrapper.write_text('#!/bin/sh\nexec ' + shlex.quote(executable) + ' --sysroot=' + shlex.quote(sdk) + ' "$@"\n')
        wrapper.chmod(0o755)
        compilers[name] = wrapper
    deps = Path.home() / 'github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic'
    env = dict(os.environ, PKG_CONFIG_PATH=str(deps / 'lib/pkgconfig'))
    command = ['cmake', '-S', str(host_source), '-B', str(STAGE / 'host-tools'), '-G', 'Ninja',
        '-DLAGOM_TOOLS_ONLY=ON', '-DENABLE_GUI_TARGETS=OFF', '-DBUILD_TESTING=OFF',
        '-DENABLE_CLANG_PLUGINS=OFF', '-DENABLE_LAGOM_CCACHE=OFF', '-DENABLE_NETWORK_DOWNLOADS=OFF',
        '-DCMAKE_BUILD_TYPE=Release', f'-DCMAKE_C_COMPILER={compilers["clang"]}',
        f'-DCMAKE_CXX_COMPILER={compilers["clang++"]}', f'-DCMAKE_OSX_SYSROOT={sdk}', f'-DCMAKE_PREFIX_PATH={deps}',
        f'-DCMAKE_INSTALL_PREFIX={STAGE / "host-install"}']
    env['SDKROOT'] = sdk
    with (STAGE / 'host-configure.log').open('w') as log:
        subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    with (STAGE / 'host-build.log').open('w') as log:
        subprocess.run(['cmake', '--build', str(STAGE / 'host-tools'), '--target', 'BindingsGenerator', '-j', '3'],
                       env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    print('PASS pinned host BindingsGenerator')

if __name__ == '__main__':
    main()
