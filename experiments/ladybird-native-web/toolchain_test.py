import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from build import resolve_build_tools


class NativeWebToolchainTest(unittest.TestCase):
    def test_resolves_pinned_compiler_and_linker_when_homebrew_aliases_move(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cellar = root / "Cellar"
            compiler = cellar / "llvm" / "23.1.6" / "bin" / "clang++"
            moved_compiler = cellar / "llvm" / "23.1.7" / "bin" / "clang++"
            linker = cellar / "lld" / "23.1.6" / "bin" / "ld.lld"
            alias_compiler = root / "opt" / "llvm" / "bin" / "clang++"
            alias_linker = Path("/opt/homebrew/bin/ld.lld")
            compiler.parent.mkdir(parents=True)
            moved_compiler.parent.mkdir(parents=True)
            linker.parent.mkdir(parents=True)
            compiler.write_bytes(b"pinned clang++")
            moved_compiler.write_bytes(b"new clang++")
            linker.write_bytes(b"pinned ld.lld")
            alias_compiler.parent.mkdir(parents=True)
            alias_compiler.symlink_to(moved_compiler)
            manifest = root / "build.json"
            manifest.write_text(json.dumps({"inputs": {
                str(alias_compiler): hashlib.sha256(compiler.read_bytes()).hexdigest(),
                str(alias_linker): hashlib.sha256(linker.read_bytes()).hexdigest(),
            }}))

            self.assertEqual(resolve_build_tools(manifest, cellar), (compiler, linker))

    def test_resolves_compiler_from_recorded_version_when_manifest_omits_its_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cellar = root / "Cellar"
            compiler = cellar / "llvm" / "23.1.6" / "bin" / "clang++"
            linker = cellar / "lld" / "23.1.6" / "bin" / "ld.lld"
            compiler.parent.mkdir(parents=True)
            linker.parent.mkdir(parents=True)
            compiler.write_text("#!/bin/sh\nprintf '%s\\n' 'clang version 23.1.6'\n")
            compiler.chmod(0o755)
            linker.write_bytes(b"ld.lld 23.1.6")
            digest = hashlib.sha256(linker.read_bytes()).hexdigest()
            manifest = root / "build.json"
            manifest.write_text(json.dumps({
                "compiler_version": "Homebrew clang version 23.1.6",
                "build_inputs": {"/opt/homebrew/bin/ld.lld": digest},
            }))

            self.assertEqual(resolve_build_tools(manifest, cellar), (compiler, linker))


if __name__ == "__main__":
    unittest.main()
