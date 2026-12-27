import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_tokenizer_candidate import add_element_selector_candidate


class ElementSelectorCandidateTest(unittest.TestCase):
    def test_selector_definitions_are_absent_when_candidate_is_disabled(self):
        source = "namespace Web::Bindings {\n} // namespace Web::Bindings\n"
        self.assertEqual(add_element_selector_candidate(source, enabled=False), source)

    def test_selector_definitions_are_added_only_for_enabled_candidate(self):
        source = "namespace Web::Bindings {\n} // namespace Web::Bindings\n"
        candidate = add_element_selector_candidate(source, enabled=True)
        self.assertIn("JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::matches)", candidate)
        self.assertIn("JS_DEFINE_NATIVE_FUNCTION(ElementPrototype::closest)", candidate)
        self.assertTrue(candidate.endswith("} // namespace Web::Bindings\n"))


if __name__ == "__main__":
    unittest.main()
