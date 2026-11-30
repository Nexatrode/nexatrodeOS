# SPDX-License-Identifier: BSD-2-Clause
import re,tempfile,unittest
from pathlib import Path
import inline_profile as profile
ROOT=Path(__file__).resolve().parents[2]
class Profile(unittest.TestCase):
 def test_inherited_whitelist(self):
  active=(ROOT/'build/ladybird-native-paint/profile/CSSParser.cpp').read_text();active=profile.extract(active,'Optional<StylePropertyAndName> Parser::convert_to_style_property(')
  expected=set(re.findall(r'case PropertyID::(\w+):',active))
  actual=set(re.findall(r'NATIVE_INLINE_PROPERTY\((\w+),',(Path(__file__).parent/'inline_properties.inc').read_text()))
  self.assertEqual(actual,expected)
 def test_checked_upstream_overlay(self):
  element=(ROOT/'experiments/ladybird-native-sites/element.cpp').read_text();css=(ROOT/'build/ladybird-native-layout/profile/CSSStyleProperties.cpp').read_text();upstream=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'
  e,c,n=profile.overlay(element,css,upstream)
  self.assertNotIn('Inline style attributes are not supported yet',e);self.assertIn('is_updating()',e);self.assertIn('set_declarations_from_text(value_or_empty)',e)
  self.assertNotIn('CSSOM mutation unavailable in this native profile',profile.extract(c,'WebIDL::ExceptionOr<void> CSSStyleProperties::set_css_text('))
  self.assertIn('native_inline_supported(property.id())',c);self.assertIn('component_value_list->is_unresolved()',c)
  self.assertIn('set_background_color',n);self.assertIn('set_margin_top',n)
  self.assertIn('Inline style attributes are not supported yet',element)
  with self.assertRaises(AssertionError):profile.overlay(element.replace('Inline style attributes are not supported yet','unexpected'),css,upstream)
 def test_inline_owner_invalidation(self):
  element=(ROOT/'experiments/ladybird-native-sites/element.cpp').read_text();css=(ROOT/'build/ladybird-native-layout/profile/CSSStyleProperties.cpp').read_text()
  e,c,n=profile.overlay(element,css,ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb')
  body=profile.extract(c,'void CSSStyleProperties::invalidate_owners(')
  self.assertIn('owner_node()',body);self.assertIn('set_needs_style_update(true)',body)
  self.assertNotIn('invalidate_style_for_style_sheet_owners',body)
 def test_changed_prototype_metadata(self):
  original=(ROOT/'build/ladybird-native-layout/profile/Intrinsics.cpp').read_text()
  generated=(ROOT/'build/ladybird-native-inline-style/generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
  result=profile.intrinsics(original,generated)
  body=profile.extract(result,'WEB_API void Intrinsics::create_web_prototype_and_constructor<CSSStyleDeclarationPrototype>')
  self.assertIn('realm.create<CSSStyleDeclarationPrototype>',body)
  self.assertNotIn('&CSSStyleDeclarationPrototype::initialize',body)
 def test_style_sink_keeps_other_guards(self):
  source=(ROOT/'experiments/ladybird-native-layout/headless_services.cpp').read_text()
  adapted=profile.services(source)
  self.assertNotIn('name=="style"sv',adapted)
  self.assertIn('ns.has_value()',adapted);self.assertIn('starts_with("on"sv)',adapted);self.assertIn('!value.has<Utf16String>()',adapted)
  self.assertIn('name=="style"sv',source)
 def test_safe_transitive_shorthands(self):
  supported=profile.active_properties();self.assertEqual(len(supported),27)
  short=profile.safe_shorthands(supported)
  self.assertTrue({'Margin','Padding','BorderTop','BorderWidth','BorderColor','BorderStyle'}<=set(short))
  self.assertNotIn('Border',short);self.assertNotIn('Background',short);self.assertNotIn('Font',short)
 def test_actual_component_consumers_guard_depth(self):
  source=(ROOT/'build/ladybird-native-paint/profile/CSSParser.cpp').read_text();adapted=profile.parser(source)
  for sig in ('ComponentValue Parser::consume_a_component_value(TokenStream<Token>& input)','void Parser::consume_a_component_value_and_do_nothing(TokenStream<Token>& input)'):
   body=profile.extract(adapted,sig);self.assertIn('DepthGuard',body);self.assertIn('native_component_admit',body)
  self.assertIn('CSS nesting exceeds native limit',adapted)
  self.assertIn('safe_shorthands.inc',adapted)
if __name__=='__main__':unittest.main()
