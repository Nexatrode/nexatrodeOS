# SPDX-License-Identifier: BSD-2-Clause
import unittest

from bindings import location_api_profile


class LocationApiProfileTest(unittest.TestCase):
    def test_exposes_upstream_same_origin_location_api_surface(self):
        profile = location_api_profile()
        for signature in (
            "stringifier attribute USVString href",
            "readonly attribute USVString origin",
            "attribute USVString protocol",
            "attribute USVString host",
            "attribute USVString hostname",
            "attribute USVString port",
            "attribute USVString pathname",
            "attribute USVString search",
            "attribute USVString hash",
            "undefined assign(USVString url)",
            "undefined replace(USVString url)",
            "undefined reload()",
        ):
            with self.subTest(signature=signature):
                self.assertIn(signature, profile)
        self.assertNotIn("ancestorOrigins", profile)


if __name__ == "__main__":
    unittest.main()
