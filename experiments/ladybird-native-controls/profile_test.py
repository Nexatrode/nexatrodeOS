# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
class Profiles(unittest.TestCase):
 def api(self):
  path=HERE/'controls_profile.py';self.assertTrue(path.exists(),'native controls overlay missing')
  spec=importlib.util.spec_from_file_location('controls_under_test',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def test_policy_only_adds_line_height(self):
  m=self.api();self.assertEqual(m.properties(),m.base_properties()|{'LineHeight':'line-height'});self.assertEqual(len(m.properties()),45)
  safe=m.parent.parent.safe_shorthands(m.properties());self.assertNotIn('Border',safe);self.assertNotIn('Font',safe);self.assertIn('Flex',safe)
 def test_restored_size_semantics_and_box_provider(self):
  m=self.api();original=m.INPUT.read_text();actual=m.input_overlay(original);upstream=m.UPSTREAM_INPUT.read_text()
  for sig in ('WebIDL::UnsignedLong HTMLInputElement::size() const','WebIDL::ExceptionOr<void> HTMLInputElement::set_size(','bool HTMLInputElement::is_single_line() const'):
   self.assertEqual(m.extract(actual,sig),m.extract(upstream,sig))
  create=m.extract(actual,'GC::Ptr<Layout::Node> HTMLInputElement::create_layout_node(')
  self.assertIn('allocate<Layout::TextInputBox>',create);self.assertIn('TypeAttributeState::Text',create);self.assertIn('is_none()',create)
  self.assertEqual(m.INPUT.read_text(),original)
 def test_size_attribute_invalidates_real_layout(self):
  m=self.api();actual=m.input_overlay(m.INPUT.read_text());body=m.extract(actual,'void HTMLInputElement::form_associated_element_attribute_changed(')
  self.assertIn('AttributeNames::size',body);self.assertIn('set_needs_style_update(true)',body)
 def test_formatting_preserves_flex_and_real_text_helper(self):
  m=self.api();actual=m.formatting_overlay(m.FORMATTING.read_text());sig='static Optional<CSS::SizeWithAspectRatio> appearance_none_text_input_auto_content_box_size('
  self.assertEqual(m.extract(actual,sig),m.extract(m.UPSTREAM_FORMATTING.read_text(),sig));self.assertIn('make<FlexFormattingContext>',actual)
 def test_provider_drift_rejected(self):
  m=self.api();text=m.INPUT.read_text().replace('WebIDL::UnsignedLong HTMLInputElement::size() const','WebIDL::UnsignedLong renamed() const')
  with self.assertRaises(AssertionError):m.input_overlay(text)
 def test_ua_generation_preserves_separate_author_limits(self):
  m=self.api();original=(m.BASE/'NativeCSS.cpp').read_text();actual=m.ua_overlay(original)
  self.assertIn('NativeControls::ua_css',actual);self.assertIn('VERIFY(css.length()<=4096)',actual);self.assertIn('css.length()>16384',actual)
  self.assertEqual((m.BASE/'NativeCSS.cpp').read_text(),original)
 def test_unprovided_input_types_fail_recoverably(self):
  m=self.api();actual=m.input_overlay(m.INPUT.read_text());body=m.extract(actual,'void HTMLInputElement::form_associated_element_attribute_changed(')
  self.assertIn('parse_type_attribute(',body);self.assertIn('NativePage::fail("This input type is not supported yet")',body)
if __name__=='__main__':unittest.main()
