#!/usr/bin/env python3
"""Check the single-mutator lock and opaque IPC compile adapters."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = ROOT / 'build/ladybird-native-dom'


def main():
    source_root = STAGE / 'source'
    executable = STAGE / 'native_sync_test'
    compiler = '/opt/homebrew/opt/llvm/bin/clang++'
    subprocess.run([
        compiler, '-std=c++20', '-Wall', '-Wextra', '-Werror',
        '-I', str(HERE), '-I', str(source_root),
        '-I', str(source_root / 'Libraries'),
        str(HERE / 'native_sync_test.cpp'), '-o', str(executable),
    ], check=True)
    subprocess.run([str(executable)], check=True)

    transport = (STAGE / 'overlay/LibIPC/Transport.h').read_text()
    message_port = (STAGE / 'overlay/LibWeb/HTML/MessagePort.h').read_text()
    assert 'LibCore/Socket.h' not in transport
    assert 'LibCore/Socket.h' not in message_port
    assert 'LibIPC/Forward.h' in message_port
    assert 'class Transport' not in transport
    print('PASS native single-mutator lock and opaque Microkit transport boundary')


if __name__ == '__main__':
    main()
