#!/usr/bin/env python3
"""Tests for reproducible Ladybird prerequisite-stage preparation."""
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from stage_validation import relocate_sdk_search_paths, sha, sync_tree, validate_base_manifest


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class StageValidationTests(unittest.TestCase):
    def test_sdk_relocation_records_the_local_toolchain_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sdk = root / "local-sdk"
            sdk.mkdir()
            tool = sdk / "bin" / "microkit"
            tool.parent.mkdir()
            tool.write_bytes(b"local microkit")
            old_sdk_tool = "/old/worktree/.cache/utm-accelerated/sdk/bin/microkit"
            base = root / "base"
            base.mkdir()
            (base / "build.json").write_text(json.dumps({
                "inputs": {old_sdk_tool: digest(b"old microkit")},
                "port_sources": {},
                "artifacts": {},
            }))

            with patch.dict(os.environ, {"LADYBIRD_NATIVE_MICROKIT_SDK": str(sdk)}):
                manifest = validate_base_manifest(base)

            self.assertNotIn(old_sdk_tool, manifest["inputs"])
            self.assertEqual(manifest["inputs"][str(tool.resolve())], sha(tool))

    def test_pds_relocation_records_local_disposable_service_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pds = root / "local-pds"
            pds.mkdir()
            service = pds / "timer_driver.elf"
            service.write_bytes(b"local timer service")
            old_service = "/old/worktree/.cache/utm-accelerated/pds/timer_driver.elf"
            base = root / "base"
            base.mkdir()
            (base / "build.json").write_text(json.dumps({
                "inputs": {old_service: digest(b"old timer service")},
                "port_sources": {},
                "artifacts": {},
            }))

            with patch.dict(os.environ, {"LADYBIRD_NATIVE_PDS_DIR": str(pds)}):
                manifest = validate_base_manifest(base)

            self.assertNotIn(old_service, manifest["inputs"])
            self.assertEqual(manifest["inputs"][str(service.resolve())], sha(service))

    def test_missing_inherited_sddf_headers_do_not_block_browser_stage(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            missing = "/old/.cache/sddf-personal-os/include/sddf/device.h"
            (base / "build.json").write_text(json.dumps({
                "inputs": {missing: digest(b"inherited header")},
                "port_sources": {},
                "artifacts": {},
            }))
            manifest = validate_base_manifest(base)
            self.assertNotIn(missing, manifest["inputs"])

    def test_unrelated_missing_inputs_are_not_ignored(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            (base / "build.json").write_text(json.dumps({
                "inputs": {"/missing/required/resource.h": digest(b"required")},
                "port_sources": {},
                "artifacts": {},
            }))
            with self.assertRaises(FileNotFoundError):
                validate_base_manifest(base)

    def test_sync_tree_removes_stale_overlay_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, destination = root / "source", root / "destination"
            source.mkdir()
            destination.mkdir()
            (source / "current.txt").write_text("current")
            (destination / "stale.txt").write_text("stale")

            sync_tree(source, destination)

            self.assertEqual((destination / "current.txt").read_text(), "current")
            self.assertFalse((destination / "stale.txt").exists())

    def test_link_command_uses_the_validated_sdk_root(self):
        command = ["ld.lld", "-L", "/old/.cache/utm-accelerated/sdk/board/qemu/lib", "-lmicrokit"]
        manifest = {"inputs": {"/new/sdk/root/bin/microkit": "hash"}}
        self.assertEqual(
            relocate_sdk_search_paths(command, manifest),
            ["ld.lld", "-L", "/new/sdk/root/board/qemu/lib", "-lmicrokit"],
        )


if __name__ == "__main__":
    unittest.main()
