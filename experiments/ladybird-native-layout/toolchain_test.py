# SPDX-License-Identifier: BSD-2-Clause
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from toolchain import manifest_tool, resolve_pinned_input, resolve_pinned_tool


class PinnedHomebrewToolTest(unittest.TestCase):
    def test_resolves_exact_immutable_llvm_version_after_alias_moves(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            cellar = root / 'Cellar'
            old = cellar / 'llvm' / '23.1.6' / 'bin' / 'clang++'
            new = cellar / 'llvm' / '23.1.7' / 'bin' / 'clang++'
            alias = root / 'opt' / 'llvm' / 'bin' / 'clang++'
            for path, data in ((old, b'compiler-23.1.6'), (new, b'compiler-23.1.7')):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            (old.parent / 'clang').write_bytes(b'clang-23.1.6')
            alias.parent.mkdir(parents=True)
            alias.symlink_to(new)
            digest = hashlib.sha256(old.read_bytes()).hexdigest()
            self.assertEqual(resolve_pinned_tool(alias, digest, cellar), old)
            manifest = root / 'build.json'
            manifest.write_text(json.dumps({'inputs': {str(alias): digest}}))
            self.assertEqual(manifest_tool(manifest, 'clang++', cellar), old)

    def test_refuses_uninstalled_pinned_version(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tool = root / 'opt' / 'llvm' / 'bin' / 'clang++'
            tool.parent.mkdir(parents=True)
            tool.write_bytes(b'new compiler')
            with self.assertRaises(FileNotFoundError):
                resolve_pinned_tool(tool, '0' * 64, root / 'Cellar')

    def test_finds_tool_recorded_in_runtime_build_input_groups(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            linker = root / 'Cellar' / 'lld' / '23.1.6' / 'bin' / 'ld.lld'
            linker.parent.mkdir(parents=True)
            linker.write_bytes(b'pinned linker')
            digest = hashlib.sha256(linker.read_bytes()).hexdigest()
            manifest = root / 'build.json'
            manifest.write_text(json.dumps({'build_inputs': {'/opt/homebrew/bin/ld.lld': digest}}))
            self.assertEqual(manifest_tool(manifest, 'ld.lld', root / 'Cellar'), linker)

    def test_finds_exact_cellar_tool_paths_and_clang_sibling(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            llvm = root / 'Cellar' / 'llvm' / '23.1.6' / 'bin'
            lld = root / 'Cellar' / 'lld' / '23.1.6' / 'bin'
            for path, data in ((llvm / 'clang++', b'clang++ pinned'),
                               (llvm / 'clang', b'clang pinned'),
                               (lld / 'ld.lld', b'ld pinned')):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            records = {str(llvm / 'clang++'): hashlib.sha256(b'clang++ pinned').hexdigest(),
                       str(lld / 'ld.lld'): hashlib.sha256(b'ld pinned').hexdigest()}
            manifest = root / 'build.json'
            manifest.write_text(json.dumps({'inputs': records}))
            self.assertEqual(manifest_tool(manifest, 'clang++', root / 'Cellar'), llvm / 'clang++')
            self.assertEqual(manifest_tool(manifest, 'clang', root / 'Cellar'), llvm / 'clang')
            self.assertEqual(manifest_tool(manifest, 'ld.lld', root / 'Cellar'), lld / 'ld.lld')

    def test_resolves_exact_build_artifacts_before_tool_aliases(self):
        with tempfile.TemporaryDirectory() as temporary:
            artifact = Path(temporary) / 'probe.o'
            artifact.write_bytes(b'compiled object')
            digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
            self.assertEqual(resolve_pinned_input(artifact, digest), artifact)
            with self.assertRaises(AssertionError):
                resolve_pinned_input(artifact, '0' * 64)


if __name__ == '__main__':
    unittest.main()
