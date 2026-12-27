#!/usr/bin/env python3
import importlib.util
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('desktop_apps_utm',ROOT/'tests/desktop_apps_utm.py')
MODULE=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ComposerSdkTest(unittest.TestCase):
    def test_ladybird_rejects_cnode17_that_exhausts_capdl_slots(self):
        with self.assertRaisesRegex(ValueError,'needs a CNode-18'):
            MODULE.validate_composer_sdk({'ROOT_CNODE_SIZE_BITS':'17'},ladybird=True)

    def test_ladybird_accepts_cnode18(self):
        self.assertEqual(MODULE.validate_composer_sdk({'ROOT_CNODE_SIZE_BITS':'18'},ladybird=True),18)

    def test_non_browser_profiles_keep_existing_sdk_requirement(self):
        self.assertEqual(MODULE.validate_composer_sdk({'ROOT_CNODE_SIZE_BITS':'17'},ladybird=False),17)


if __name__=='__main__':
    unittest.main()
