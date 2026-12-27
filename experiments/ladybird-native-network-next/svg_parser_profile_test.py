#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from svg_parser_profile import OLD_ATTRIBUTE_GUARD, OLD_CLASSIFIER, OLD_FACTORY_GUARD, SVG_ATTRIBUTE_GUARD, SVG_CLASSIFIER, adapt, adapt_element_factory, adapt_namespaced_attribute_callback, classify_unsupported_tag


class SvgParserProfileTests(unittest.TestCase):
    def test_svg_is_admitted_but_mathml_remains_unsupported(self):
        self.assertEqual(classify_unsupported_tag('svg'), 0)
        self.assertEqual(classify_unsupported_tag('math'), 1)
        self.assertEqual(classify_unsupported_tag('template'), 2)
        self.assertEqual(classify_unsupported_tag('x-widget'), 3)
        self.assertEqual(classify_unsupported_tag('div'), 0)

    def test_rust_admission_hook_keeps_only_mathml_in_the_unsupported_bucket(self):
        self.assertEqual(adapt(OLD_CLASSIFIER), SVG_CLASSIFIER)

    def test_element_factory_admits_svg_namespace_as_inert_dom_element(self):
        source = OLD_FACTORY_GUARD + '\n    auto name=QualifiedName(local,{},ns);\n'
        changed = adapt_element_factory(source)
        self.assertIn('ns!=Namespace::HTML && ns!=Namespace::SVG', changed)
        self.assertIn('document.realm().create<Element>(document,move(name))', changed)

    def test_namespaced_attributes_do_not_mutate_unqualified_dom_caches(self):
        changed = adapt_namespaced_attribute_callback(OLD_ATTRIBUTE_GUARD)
        self.assertEqual(changed, SVG_ATTRIBUTE_GUARD)
        self.assertIn('if(namespace_.has_value())return;', changed)

    def test_svg_candidate_reapplies_bounded_tokenizer_history_before_rebuild(self):
        builder = Path(__file__).with_name('prepare_svg_dom_candidate.py').read_text()
        self.assertIn('from tokenizer_comment_profile import apply as apply_bounded_position_history', builder)
        self.assertIn('TOKENIZER.write_text(apply_bounded_position_history(tokenizer))', builder)
        self.assertLess(builder.index('TOKENIZER.write_text('), builder.index('subprocess.run(command'))


if __name__ == '__main__':
    unittest.main()
