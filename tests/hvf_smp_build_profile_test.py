import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("hvf_smp_build", ROOT / "experiments/hvf-smp/build.py")
BUILD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILD)


class RootCNodeBuildProfile(unittest.TestCase):
    def test_custom_root_cnode_bits_are_passed_to_kernel(self):
        board = type("Board", (), {"kernel_options": {"QEMU_GIC_VERSION": "3"}})()
        options = BUILD.configured_kernel_options(board, 18)
        self.assertEqual(options["KernelRootCNodeSizeBits"], "18")
        self.assertEqual(options["QEMU_MEMORY"], "2048")
        self.assertEqual(BUILD.configured_kernel_options(board, 18, 3072)["QEMU_MEMORY"], "3072")

    def test_custom_root_cnode_rebuilds_matching_initializer(self):
        self.assertNotIn("--skip-initialiser", BUILD.sdk_build_arguments(18, Path("/sel4")))

    def test_default_root_cnode_keeps_verified_release_initializer(self):
        self.assertIn("--skip-initialiser", BUILD.sdk_build_arguments(17, Path("/sel4")))


if __name__ == "__main__":
    unittest.main()
