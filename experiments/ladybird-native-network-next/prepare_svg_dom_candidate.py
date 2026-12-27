#!/usr/bin/env python3
"""Build a disposable parser candidate that admits upstream SVG namespace nodes."""

import os
import subprocess
from pathlib import Path

from svg_parser_profile import adapt
from tokenizer_comment_profile import apply as apply_bounded_position_history

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / 'build/ladybird-tokenizer-candidate'
PARSER = STAGE / 'port/Libraries/LibWeb/HTML/Parser/Rust/src/parser.rs'
TOKENIZER = STAGE / 'port/Libraries/LibWeb/HTML/Parser/Rust/src/tokenizer.rs'


def main() -> None:
    assert STAGE.parent == ROOT / 'build' and STAGE.name == 'ladybird-tokenizer-candidate'
    assert (STAGE / 'candidate-build.json').exists(), 'expected isolated candidate build metadata'
    source = PARSER.read_text()
    PARSER.write_text(adapt(source))
    # The staged source is recopied from the upstream checkout for each
    # candidate. Reapply the previously verified 1 MiB comment/attribute
    # position-history bound before rebuilding the Rust parser archive.
    tokenizer = TOKENIZER.read_text()
    TOKENIZER.write_text(apply_bounded_position_history(tokenizer))
    command = [
        'cargo', '+nightly-2026-09-25', 'build', '--offline', '--locked', '--release', '--jobs', '1',
        '-Zjson-target-spec', '-Zbuild-std=core,alloc,compiler_builtins',
        '-Zbuild-std-features=compiler-builtins-mem', '--manifest-path', str(STAGE / 'port/Cargo.toml'),
        '--target', str(STAGE / 'aarch64-nexatrode.json'), '--target-dir', str(STAGE / 'rust-target'), '-p', 'libjs_rust',
    ]
    env = dict(os.environ, CARGO_NET_OFFLINE='true')
    subprocess.run(command, cwd=ROOT, env=env, check=True)
    env['LADYBIRD_SVG_NAMESPACE_CANDIDATE'] = '1'
    subprocess.run(['python3', str(Path(__file__).with_name('build_tokenizer_candidate.py'))], cwd=ROOT, env=env, check=True)
    print('PASS disposable SVG namespace parser archive rebuilt')


if __name__ == '__main__':
    main()
