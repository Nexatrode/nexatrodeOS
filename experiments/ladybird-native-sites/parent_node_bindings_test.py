#!/usr/bin/env python3
"""Guard the upstream ParentNode selector bindings and guest regression."""
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class ParentNodeBindings(unittest.TestCase):
    def test_document_and_element_bind_the_upstream_selector_methods(self):
        build = (HERE / "build.py").read_text()
        self.assertIn('DocumentPrototype::query_selector', build)
        self.assertIn('DocumentPrototype::query_selector_all', build)
        self.assertIn('ElementPrototype::query_selector', build)
        self.assertIn('ElementPrototype::query_selector_all', build)
        self.assertIn('impl->query_selector(selectors)', build)
        self.assertIn('impl->query_selector_all(selectors)', build)
        self.assertIn('ElementPrototype::matches', build)
        self.assertIn('ElementPrototype::closest', build)
        self.assertIn('impl->matches(selectors)', build)
        self.assertIn('impl->closest(selectors)', build)
        self.assertIn('throw_dom_exception_if_needed', build)

    def test_guest_checks_scoped_and_static_query_results(self):
        exercise = (HERE / "exercise.py").read_text()
        fixture = (HERE / "fixture_server.py").read_text()
        verify = (HERE / "verify.py").read_text()
        self.assertIn("LADYBIRD_SITE_PARENT_NODE_ONLY", exercise)
        self.assertIn("query-selector-static-snapshot", fixture)
        self.assertIn("query-selector-invalid-syntax", fixture)
        self.assertIn("query-selector-matches-closest", fixture)
        self.assertIn("invalidMatches&&invalidClosest", fixture)
        self.assertIn("query-selector-matches-closest", exercise)
        self.assertIn("parent_node_bindings_test.py", verify)


if __name__ == "__main__":
    unittest.main()
