#!/usr/bin/env python3
"""Guard the unsupported import-map boundary in the native classic profile."""
import unittest

from scripts_profile import disable_unimplemented_import_map_registration


class ScriptProfileTests(unittest.TestCase):
    def test_import_maps_dispatch_error_without_registering_partial_map(self):
        registration = (
            "m_result.get<GC::Ref<ImportMapParseResult>>()->"
            "register_import_map(as<Window>(relevant_global_object(*this)));"
        )
        transformed = disable_unimplemented_import_map_registration(
            "if (m_script_type == ScriptType::ImportMap) { " + registration + " }"
        )
        self.assertIn("NativeScripts::error(*this);", transformed)
        self.assertNotIn("register_import_map", transformed)

    def test_profile_fails_if_upstream_import_map_shape_changes(self):
        with self.assertRaises(AssertionError):
            disable_unimplemented_import_map_registration("upstream changed")


if __name__ == "__main__":
    unittest.main()
