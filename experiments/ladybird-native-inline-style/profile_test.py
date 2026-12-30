# SPDX-License-Identifier: BSD-2-Clause
import re,tempfile,unittest
from pathlib import Path
import inline_profile as profile
from prepare import STAGE
ROOT=Path(__file__).resolve().parents[2]
class Profile(unittest.TestCase):
 def test_inherited_whitelist(self):
  active=(ROOT/'build/ladybird-native-paint/profile/CSSParser.cpp').read_text();active=profile.extract(active,'Optional<StylePropertyAndName> Parser::convert_to_style_property(')
  expected=set(re.findall(r'case PropertyID::(\w+):',active))
  # Scroll overflow and rounded-corner longhands are native-profile
  # extensions consumed by the existing scroll and paint paths.
  expected.update(('OverflowX','OverflowY','BorderTopLeftRadius','BorderTopRightRadius','BorderBottomRightRadius','BorderBottomLeftRadius'))
  actual=set(re.findall(r'NATIVE_INLINE_PROPERTY\((\w+),',(Path(__file__).parent/'inline_properties.inc').read_text()))
  self.assertEqual(actual,expected)
 def test_property_probe_uses_prerequisite_link_recipe_before_sites_build(self):
  source=(Path(__file__).parent/'inline_parser_profile.py').read_text()
  self.assertIn("active_link=json.loads((PAINT/'link-command.json').read_text())",source)
  self.assertNotIn("build/ladybird-native-sites/link-command.json",source)
 def test_checked_upstream_overlay(self):
  element=(ROOT/'experiments/ladybird-native-sites/element.cpp').read_text();css=(ROOT/'build/ladybird-native-layout/profile/CSSStyleProperties.cpp').read_text();upstream=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'
  e,c,n=profile.overlay(element,css,upstream)
  self.assertNotIn('Inline style attributes are not supported yet',e);self.assertIn('is_updating()',e);self.assertIn('set_declarations_from_text(value_or_empty)',e)
  self.assertIn('Native inline event handlers are not supported',e);self.assertIn('starts_with("on"sv)',e)
  self.assertNotIn('CSSOM mutation unavailable in this native profile',profile.extract(c,'WebIDL::ExceptionOr<void> CSSStyleProperties::set_css_text('))
  self.assertIn('property.is_custom_property() && !native_inline_supported(property.id())',c);self.assertNotIn('component_value_list->is_unresolved()',c)
  self.assertIn('style.custom_property_count()>64',c);self.assertIn('style.properties().size()+style.custom_property_count()',c)
  self.assertIn('set_background_color',n);self.assertIn('set_margin_top',n)
  self.assertIn('Inline style attributes are not supported yet',element)
  with self.assertRaises(AssertionError):profile.overlay(element.replace('Inline style attributes are not supported yet','unexpected'),css,upstream)
 def test_inline_owner_invalidation(self):
  element=(ROOT/'experiments/ladybird-native-sites/element.cpp').read_text();css=(ROOT/'build/ladybird-native-layout/profile/CSSStyleProperties.cpp').read_text()
  e,c,n=profile.overlay(element,css,ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb')
  body=profile.extract(c,'void CSSStyleProperties::invalidate_owners(')
  self.assertIn('owner_node()',body);self.assertIn('set_needs_style_update(true)',body)
  self.assertNotIn('invalidate_style_for_style_sheet_owners',body)
 def test_bounded_inline_custom_properties_feed_upstream_var_substitution(self):
  script=(Path(__file__).parent/'fixtures/inline.js').read_text()
  self.assertIn("declaration.setProperty('--unported', '42px')",script)
  self.assertIn("declaration.setProperty('--inline-accent', '#118844')",script)
  self.assertIn("declaration.setProperty('width', 'var(--unported)')",script)
  self.assertIn("getComputedStyle(document.getElementById('child')).color === 'rgb(17, 136, 68)'",script)
  self.assertIn("__httpsCheck('inline-custom-property'",script)
  self.assertIn("declaration.getPropertyValue('--unported') === '42px'",script)
  self.assertIn("style='color:var(--inline-accent)'",(Path(__file__).parent/'fixture_server.py').read_text())
  source=(Path(__file__).parent/'inline_profile.py').read_text()
  self.assertIn('style.custom_property_count()>64',source)
  self.assertIn('NativeInline::stored(style.properties().size()+style.custom_property_count()',source)
 def test_changed_prototype_metadata(self):
  original=(ROOT/'build/ladybird-native-layout/profile/Intrinsics.cpp').read_text()
  generated=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
  result=profile.intrinsics(original,generated)
  body=profile.extract(result,'WEB_API void Intrinsics::create_web_prototype_and_constructor<CSSStyleDeclarationPrototype>')
  self.assertIn('realm.create<CSSStyleDeclarationPrototype>',body)
  self.assertNotIn('&CSSStyleDeclarationPrototype::initialize',body)
 def test_style_sink_keeps_other_guards(self):
  source=(ROOT/'experiments/ladybird-native-layout/headless_services.cpp').read_text()
  adapted=profile.services(source)
  self.assertNotIn('name=="style"sv',adapted)
  self.assertNotIn('get_trusted_types_compliant_attribute_value',adapted)
  upstream=(ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/TrustedTypes/TrustedTypePolicy.cpp').read_text()
  self.assertIn('get_trusted_types_compliant_attribute_value',upstream)
  self.assertIn('name=="style"sv',source)
 def test_mutation_observer_service_uses_upstream_compound_microtask_algorithm(self):
  original=(ROOT/'experiments/ladybird-native-layout/headless_services.cpp').read_text()
  adapted=profile.services(original)
  self.assertNotIn('queue_mutation_observer_microtask(){printf',adapted)
  self.assertNotIn('queue_mutation_observer_microtask()',adapted)
  upstream=(ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/Bindings/MainThreadVM.cpp').read_text()
  body=profile.mutation_observer_service(upstream)
  for marker in ('mutation_observer_microtask_queued','pending_mutation_observers','take_records()','invoke_callback(callback','slotchange'):
   self.assertIn(marker,body)
  self.assertIn('HTML::main_thread_event_loop().vm()',body)
  self.assertNotIn('main_thread_vm()',body)
 def test_safe_transitive_shorthands(self):
  supported=profile.active_properties()
  # The bounded effect player extends the inherited inline policy.
  inherited=set(re.findall(r'NATIVE_INLINE_PROPERTY\((\w+),',(Path(__file__).parent/'inline_properties.inc').read_text()))
  self.assertEqual(set(supported),inherited|{'Opacity','Transform','MixBlendMode','Filter','BackdropFilter'})
  self.assertTrue({'TextShadow','OverflowX','OverflowY','BorderTopLeftRadius','BorderBottomRightRadius'}<=set(supported))
  short=profile.safe_shorthands(supported)
  self.assertTrue({'Margin','Padding','BorderTop','BorderWidth','BorderColor','BorderStyle','BorderRadius'}<=set(short))
  self.assertNotIn('Border',short);self.assertNotIn('Background',short);self.assertNotIn('Font',short)
  border_longhands={f'Native{name}':name for name in (
   'border-width','border-style','border-color','border-top-width','border-right-width','border-bottom-width','border-left-width',
   'border-top-style','border-right-style','border-bottom-style','border-left-style','border-top-color','border-right-color','border-bottom-color','border-left-color',
   'border-image','border-image-source','border-image-slice','border-image-width','border-image-outset','border-image-repeat')}
  border_short=profile.safe_shorthands(supported|border_longhands)
  self.assertIn('Border',border_short)
  self.assertNotIn('BorderWidth',border_short);self.assertNotIn('BorderStyle',border_short);self.assertNotIn('BorderColor',border_short)
 def test_actual_component_consumers_guard_depth(self):
  source=(ROOT/'build/ladybird-native-paint/profile/CSSParser.cpp').read_text();adapted=profile.parser(source)
  for sig in ('ComponentValue Parser::consume_a_component_value(TokenStream<Token>& input)','void Parser::consume_a_component_value_and_do_nothing(TokenStream<Token>& input)'):
   body=profile.extract(adapted,sig);self.assertIn('DepthGuard',body);self.assertIn('native_component_admit',body)
  self.assertIn('CSS nesting exceeds native limit',adapted)
  self.assertIn('safe_shorthands.inc',adapted)
  inline=(ROOT/'experiments/ladybird-native-inline-style/inline_profile.py').read_text()
  self.assertIn('style.custom_property_count()>64',inline);self.assertIn('!NativeInline::name(property.key.bytes_as_string_view().length())',inline)
if __name__=='__main__':unittest.main()
