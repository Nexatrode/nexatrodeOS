#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
import unittest

from substitution_profile import MAX_SUBSTITUTION_CONTEXTS, adapt


class SubstitutionProfileTest(unittest.TestCase):
    def test_adapts_upstream_guard_with_fail_closed_depth_limit(self):
        source = "void guard() {\n    m_contexts.append(context);\n}\n"
        result = adapt(source)
        self.assertIn(f"max_substitution_contexts = {MAX_SUBSTITUTION_CONTEXTS}", result)
        self.assertIn("context.is_cyclic = true", result)
        self.assertIn("context.is_cyclic = true;\n        return;\n    }\n    m_contexts.append(context);", result)
        self.assertEqual(result.count("m_contexts.append(context);"), 1)

    def test_rejects_upstream_source_drift(self):
        with self.assertRaises(AssertionError):
            adapt("void guard() {}\n")


if __name__ == "__main__":
    unittest.main()
