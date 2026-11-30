# SPDX-License-Identifier: BSD-2-Clause
"""Checked upstream text sizing, WebIDL reflection and a bounded native UA host."""
import importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
FLEX=ROOT/'experiments/ladybird-native-flex';BASE=ROOT/'build/ladybird-native-flex';WEB=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb'
for path in (FLEX,ROOT/'experiments/ladybird-native-inline-style',ROOT/'experiments/ladybird-native-history',ROOT/'experiments/ladybird-native-sites'):
 if str(path) not in sys.path:sys.path.append(str(path))
spec=importlib.util.spec_from_file_location('controls_flex_generator',FLEX/'flex_profile.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
extract=parent.parent.extract;sha=parent.parent.sha;base_properties=parent.properties
def replace(text,signature,replacement):
 assert text.count(signature)==1,signature
 return parent.parent.replace(text,signature,replacement)
INPUT=ROOT/'build/ladybird-native-forms/profile/HTMLInputElement.cpp';UPSTREAM_INPUT=WEB/'HTML/HTMLInputElement.cpp'
FORMATTING=BASE/'FormattingContext.cpp';UPSTREAM_FORMATTING=WEB/'Layout/FormattingContext.cpp'
FONT_PROVIDER=ROOT/'build/ladybird-native-layout/profile/NativeFonts.cpp'
def properties():return base_properties()|{'LineHeight':'line-height'}
def input_overlay(original):
 upstream=UPSTREAM_INPUT.read_text();text=original
 for signature in ('WebIDL::UnsignedLong HTMLInputElement::size() const','WebIDL::ExceptionOr<void> HTMLInputElement::set_size(','bool HTMLInputElement::is_single_line() const','void HTMLInputElement::adjust_computed_style('):text=replace(text,signature,extract(upstream,signature))
 signature='GC::Ptr<Layout::Node> HTMLInputElement::create_layout_node(';body=extract(text,signature);declaration=body[:body.index('{')]
 text=replace(text,signature,declaration+'''{
 VERIFY(type_state()==TypeAttributeState::Text);
 if(style->display().is_none() || style->display().is_contents())return nullptr;
 return heap().allocate<Layout::TextInputBox>(document(),this,move(style));
}''')
 signature='void HTMLInputElement::form_associated_element_attribute_changed(';body=extract(text,signature);at=body.rindex('}')
 marker='VERIFY(!get_attribute(HTML::AttributeNames::type).has_value() || get_attribute_value(HTML::AttributeNames::type)=="text"sv);';assert body.count(marker)==1
 body=body.replace(marker,'auto type_value=get_attribute_value(HTML::AttributeNames::type);if(parse_type_attribute(type_value.bytes_as_string_view())!=TypeAttributeState::Text){NativePage::fail("This input type is not supported yet");return;}',1);at=body.rindex('}')
 text=replace(text,signature,body[:at]+'\n if(name==HTML::AttributeNames::size)set_needs_style_update(true);\n'+body[at:])
 return '#include "page_limits.h"\n#include <LibWeb/Layout/TextInputBox.h>\n'+text
def formatting_overlay(original):
 signature='static Optional<CSS::SizeWithAspectRatio> appearance_none_text_input_auto_content_box_size('
 text=replace(original,signature,extract(UPSTREAM_FORMATTING.read_text(),signature))
 # The min/max sizing pass supplies a non-auto tentative height. The pinned
 # algorithm must test that argument, rather than re-reading the auto style.
 signature='CSSPixels FormattingContext::tentative_height_for_replaced_element('
 body=extract(text,signature)
 old='should_treat_width_as_auto(box, available_space) && should_treat_height_as_auto(box, available_space) && intrinsic.has_height()'
 assert body.count(old)==1
 body=body.replace(old,'should_treat_width_as_auto(box, available_space) && computed_height.is_auto() && intrinsic.has_height()',1)
 return replace(text,signature,body)
def ua_overlay(original):
 marker='void install_ua(Web::DOM::Document& document,StringView css) {';assert original.count(marker)==1
 inserted='''
 StringBuilder combined;combined.append(css);combined.append(StringView{NativeControls::ua_css,sizeof(NativeControls::ua_css)-1});
 auto native_ua=combined.to_byte_string();css=native_ua.view();
'''
 return '#include "control_ua.h"\n#include <AK/StringBuilder.h>\n'+original.replace(marker,marker+inserted,1)
def font_overlay(original):
 marker='VERIFY(size>0 && size<=256);';assert original.count(marker)==1
 return '#include "page_limits.h"\n'+original.replace(marker,'if(!(size>0 && size<=256)){NativePage::fail("Font size exceeds native provider limit");size=12;}',1)
def prepare(stage):
 old=parent.properties;parent.properties=properties
 try:record=parent.prepare(stage)
 finally:parent.properties=old
 # Re-run the genuine generator over the same owned interface set, adding size.
 spec=importlib.util.spec_from_file_location('controls_binding_generator',ROOT/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 g.STAGE=stage;g.PROFILES=json.loads((stage/'binding-profile.json').read_text())['interfaces']
 assert ' size;' not in g.PROFILES['HTML/HTMLInputElement'];g.PROFILES['HTML/HTMLInputElement']+=' attribute unsigned long size;';g.main()
 outputs={stage/'HTMLInputElement.cpp':input_overlay(INPUT.read_text()),stage/'FormattingContext.cpp':formatting_overlay((stage/'FormattingContext.cpp').read_text()),stage/'NativeCSS.cpp':ua_overlay((stage/'NativeCSS.cpp').read_text()),stage/'NativeFonts.cpp':font_overlay(FONT_PROVIDER.read_text())}
 for path,text in outputs.items():path.write_text(text)
 # The second generator pass changes owned IDL/header inputs; immutable predecessors stay pinned.
 for group in ('inputs','outputs'):
  for name in record[group]:
   if Path(name).is_relative_to(stage):record[group][name]=sha(Path(name))
 for path in (Path(__file__),HERE/'control_ua.h',FONT_PROVIDER,INPUT,UPSTREAM_INPUT,UPSTREAM_FORMATTING,WEB/'Layout/TextInputBox.cpp',WEB/'Layout/TextInputBox.h'):
  record['inputs'][str(path)]=sha(path)
 for path in [*outputs,stage/'generated/LibWeb/Bindings/HTMLInputElement.cpp',stage/'binding-profile.json',*list((stage/'idl').rglob('*.idl'))]:record['outputs'][str(path)]=sha(path)
 (stage/'generated-inputs.json').write_text(json.dumps(record,indent=2)+'\n');return record
validate=parent.validate
