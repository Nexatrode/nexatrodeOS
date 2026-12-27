#!/usr/bin/env python3
"""Contracts for reproducible native Ladybird phone SDK overlays."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "prepare_ladybird_sdk", ROOT / "experiments/mobile-browser/prepare_ladybird_sdk.py"
)
prepare_ladybird_sdk = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prepare_ladybird_sdk)


class LadybirdSdkOverlayTests(unittest.TestCase):
    def test_requires_four_core_cnode18_sdk(self):
        self.assertEqual(prepare_ladybird_sdk.validate_sdk_config({
            "ROOT_CNODE_SIZE_BITS": 18, "MAX_NUM_NODES": 4,
        }), (18, 4))
        with self.assertRaisesRegex(ValueError, "CNode-18"):
            prepare_ladybird_sdk.validate_sdk_config({
                "ROOT_CNODE_SIZE_BITS": 17, "MAX_NUM_NODES": 4,
            })
        with self.assertRaisesRegex(ValueError, "four CPU cores"):
            prepare_ladybird_sdk.validate_sdk_config({
                "ROOT_CNODE_SIZE_BITS": 18, "MAX_NUM_NODES": 2,
            })

    def test_overlay_reuses_only_public_inputs_and_records_sdk_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cache = root / "cache"
            base = cache / "utm-accelerated"
            sdk_build = root / "cnode18-sdk"
            output = root / "overlay"
            base.mkdir(parents=True)
            (base / "sdk").mkdir()
            (base / "sdk/board/qemu_virt_aarch64_el1/smp-debug/include/kernel").mkdir(parents=True)
            config = base / "sdk/board/qemu_virt_aarch64_el1/smp-debug/include/kernel/gen_config.json"
            config.write_text(json.dumps({"ROOT_CNODE_SIZE_BITS": 17, "MAX_NUM_NODES": 2}))
            for name in ("pds", "sel4-install"):
                (base / name).mkdir()
            (base / "template.plist").write_text("public-template")
            for name in ("sddf-personal-os", "mbedtls-3.6.2"):
                (cache / name).mkdir()
            sdk_config = sdk_build / "sdk/board/qemu_virt_aarch64_el1/smp-debug/include/kernel"
            sdk_config.mkdir(parents=True)
            (sdk_config / "gen_config.json").write_text(json.dumps({
                "ROOT_CNODE_SIZE_BITS": 18, "MAX_NUM_NODES": 4,
            }))
            sdk_bin = sdk_build / "sdk/bin"
            sdk_bin.mkdir(parents=True)
            (sdk_bin / "microkit").write_text("pinned composer")

            manifest = prepare_ladybird_sdk.assemble_overlay(base, sdk_build, output)

            inputs = output / "inputs"
            self.assertEqual((inputs / "pds").resolve(), (base / "pds").resolve())
            self.assertEqual((inputs / "sel4-install").resolve(), (base / "sel4-install").resolve())
            self.assertEqual((inputs / "template.plist").resolve(), (base / "template.plist").resolve())
            self.assertEqual((inputs / "sdk").resolve(), (sdk_build / "sdk").resolve())
            self.assertEqual((output / "sddf-personal-os").resolve(), (cache / "sddf-personal-os").resolve())
            self.assertEqual((output / "mbedtls-3.6.2").resolve(), (cache / "mbedtls-3.6.2").resolve())
            self.assertEqual(manifest["sdk_root_cnode_size_bits"], 18)
            self.assertEqual(manifest["sdk_max_num_nodes"], 4)
            self.assertTrue(manifest["sdk_config_sha256"])
            self.assertTrue(manifest["composer_sha256"])
            self.assertEqual(json.loads((output / "ladybird-sdk-overlay.json").read_text()), manifest)
            self.assertEqual(
                prepare_ladybird_sdk.validate_overlay_inputs(inputs), manifest
            )
            wrong_pds = root / "wrong-pds"
            wrong_pds.mkdir()
            (inputs / "pds").unlink()
            (inputs / "pds").symlink_to(wrong_pds)
            with self.assertRaisesRegex(ValueError, "does not match its recorded target"):
                prepare_ladybird_sdk.validate_overlay_inputs(inputs)

    def test_one_step_prepare_returns_build_inputs_from_existing_sdk(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            base = root / "utm-public"
            sdk = root / "cnode18-sdk"
            output = root / "overlay"
            base.mkdir()
            for name in ("pds", "sel4-install"):
                (base / name).mkdir()
            (base / "template.plist").write_text("public-template")
            (root / "sddf-personal-os").mkdir()
            (root / "mbedtls-3.6.2").mkdir()
            config = sdk / "sdk/board/qemu_virt_aarch64_el1/smp-debug/include/kernel/gen_config.json"
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps({"ROOT_CNODE_SIZE_BITS": 18, "MAX_NUM_NODES": 4}))
            microkit = sdk / "sdk/bin/microkit"
            microkit.parent.mkdir(parents=True)
            microkit.write_text("pinned composer")

            inputs, manifest = prepare_ladybird_sdk.prepare_mobile_inputs(
                base, sdk, output, build_sdk=False
            )

            self.assertEqual(inputs, (output / "inputs").resolve())
            self.assertEqual((inputs / "sdk").resolve(), (sdk / "sdk").resolve())
            self.assertEqual(manifest["sdk_root_cnode_size_bits"], 18)
            self.assertTrue((output / "ladybird-sdk-overlay.json").is_file())

    def test_builder_input_resolution_allows_one_step_only_for_ladybird(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaisesRegex(ValueError, "requires --ladybird"):
                prepare_ladybird_sdk.resolve_mobile_inputs(
                    None, False, root / "base", root / "sdk", root / "overlay"
                )
            with self.assertRaisesRegex(ValueError, "choose either"):
                prepare_ladybird_sdk.resolve_mobile_inputs(
                    root / "manual", True, root / "base", root / "sdk", root / "overlay"
                )
            manual = root / "manual"
            manual.mkdir()
            resolved, manifest = prepare_ladybird_sdk.resolve_mobile_inputs(
                manual, True, None, None, None
            )
            self.assertEqual(resolved, manual.resolve())
            self.assertIsNone(manifest)


if __name__ == "__main__":
    unittest.main()
