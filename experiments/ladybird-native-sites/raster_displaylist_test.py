#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Run the bounded upstream display-list raster against real frame pixels."""
import os
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

MICROKIT_STUB = r'''#pragma once
#include <stdint.h>
typedef uintptr_t seL4_Word;
typedef unsigned microkit_channel;
typedef struct { uint64_t label; unsigned count; } microkit_msginfo;
static inline microkit_msginfo microkit_msginfo_new(uint64_t label, unsigned count) { return (microkit_msginfo){ label, count }; }
static inline unsigned microkit_msginfo_get_label(microkit_msginfo info) { return (unsigned)info.label; }
static inline unsigned microkit_msginfo_get_count(microkit_msginfo info) { return info.count; }
static inline microkit_msginfo microkit_ppcall(unsigned channel, microkit_msginfo info) { (void)channel; return info; }
static inline uint64_t microkit_mr_get(unsigned index) { (void)index; return 0; }
static inline void microkit_notify(unsigned channel) { (void)channel; }
static inline void microkit_dbg_puts(char const* text) { (void)text; }
'''


def main():
    with tempfile.TemporaryDirectory(prefix='ladybird-displaylist-raster-') as temporary:
        temporary = Path(temporary)
        (temporary / 'microkit.h').write_text(MICROKIT_STUB)
        mono_assets = ROOT / 'experiments/ladybird-native-layout/assets'
        assembly = ''
        for symbol, filename in (
            ('source_code_pro', 'SourceCodePro-Regular.ttf'),
            ('source_code_pro_bold', 'SourceCodePro-Bold.ttf'),
            ('source_code_pro_italic', 'SourceCodePro-It.ttf'),
            ('source_code_pro_bold_italic', 'SourceCodePro-BoldIt.ttf'),
        ):
            path = mono_assets / filename
            assembly += (f'.section __TEXT,__const\n.balign 16\n'
                         f'.global _native_{symbol}_start\n.global _native_{symbol}_end\n'
                         f'_native_{symbol}_start:\n.incbin "{path}"\n'
                         f'_native_{symbol}_end:\n')
        assembly_path = temporary / 'MonoAssets.S'
        assembly_path.write_text(assembly)
        asset_object = temporary / 'MonoAssets.o'
        subprocess.run(['cc', '-c', str(assembly_path), '-o', str(asset_object)], check=True)
        executable = temporary / 'raster-test'
        command = [
            'cc', '-std=gnu17', '-O1', '-g', '-fsanitize=address,undefined',
            '-DRASTER_EXTERNAL_MONO_FONTS',
            '-I', str(temporary),
            '-I', str(ROOT / 'experiments/ladybird-native-images'),
            '-I', str(ROOT / 'experiments/ladybird-native-controls'),
            '-I', str(ROOT / 'build/netsurf-native/deps/stb'),
            str(HERE / 'raster_gradient_test.c'), str(HERE / 'raster.c'),
            str(asset_object), '-lm', '-o', str(executable),
        ]
        subprocess.run(command, check=True)
        font = ROOT / 'experiments/slint-notes/assets/fonts/Roboto-Regular.ttf'
        subprocess.run([str(executable)], check=True, timeout=30,
                       env=dict(os.environ, NATIVE_RASTER_TEST_FONT=str(font)))
    print('PASS upstream display-list raster pixels, built-in fixed-width face, and bounded dynamic web-font registration')


if __name__ == '__main__':
    main()
