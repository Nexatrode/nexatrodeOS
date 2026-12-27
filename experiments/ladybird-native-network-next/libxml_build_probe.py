#!/usr/bin/env python3
"""Probe a freestanding guest build of Ladybird's pinned libxml2 source.

The resulting archive is experimental: it is not connected to the browser,
and its filesystem, external-entity, allocation and concurrency behavior has
not been audited for untrusted input.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('/Volumes/untitled/github/ladybird/Build/vcpkg/buildtrees/libxml2/src/v2.13.8-66cf7e0652.clean')
STAGE = ROOT / 'build/ladybird-libxml-native-probe'
SDK = Path('/Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/sdk/board/qemu_virt_aarch64_el1/smp-debug/include')
SYSROOT = ROOT / 'build/netsurf-native/sysroot/include'


def main():
    assert (SOURCE / 'parser.c').is_file() and (SYSROOT / 'stdlib.h').is_file() and SDK.is_dir()
    STAGE.mkdir(parents=True, exist_ok=True)
    flags = f'-ffreestanding -fno-stack-protector -I{SYSROOT} -I{SDK}'
    config = [
        'cmake', '-S', str(SOURCE), '-B', str(STAGE), '-G', 'Ninja',
        '-DCMAKE_SYSTEM_NAME=Generic', '-DCMAKE_C_COMPILER=/opt/homebrew/opt/llvm/bin/clang',
        '-DCMAKE_C_COMPILER_TARGET=aarch64-none-elf', '-DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY',
        '-DCMAKE_BUILD_TYPE=Release', f'-DCMAKE_C_FLAGS={flags}', '-DBUILD_SHARED_LIBS=OFF',
    ]
    for feature in ('C14N', 'CATALOG', 'DEBUG', 'FTP', 'HTML', 'HTTP', 'ICONV', 'ICU',
                    'LEGACY', 'LZMA', 'MODULES', 'OUTPUT', 'PATTERN', 'PROGRAMS', 'PYTHON',
                    'READER', 'REGEXPS', 'SCHEMAS', 'SCHEMATRON', 'TESTS', 'THREADS',
                    'THREAD_ALLOC', 'WRITER', 'XINCLUDE', 'XPATH', 'XPTR', 'ZLIB'):
        config.append(f'-DLIBXML2_WITH_{feature}=OFF')
    with (STAGE / 'configure.log').open('w') as log:
        subprocess.run(config, check=True, stdout=log, stderr=subprocess.STDOUT)
    with (STAGE / 'build.log').open('w') as log:
        subprocess.run(['cmake', '--build', str(STAGE), '--target', 'LibXml2', '-j', '4'],
                       check=True, stdout=log, stderr=subprocess.STDOUT)
    print('Native libxml2 archive built; runtime integration and security are unverified')


if __name__ == '__main__':
    main()
