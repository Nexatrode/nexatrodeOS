# SPDX-License-Identifier: BSD-2-Clause
"""One active native property policy and a guard at real recursive token consumption."""
import importlib.util,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];PAINT=ROOT/'build/ladybird-native-paint';PROPERTIES=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/CSS/Properties.json'
spec=importlib.util.spec_from_file_location('inline_parser_extract',ROOT/'experiments/ladybird-native-layout/adapt.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);extract=module.function

def property_id(name):return ''.join(part[:1].upper()+part[1:] for part in name.split('-'))
def active_properties():
 source=PAINT/'profile/CSSParser.cpp'
 assert "('CSSParser',STAGE/'profile/CSSParser.cpp')" in (ROOT/'experiments/ladybird-native-paint/build.py').read_text()
 # The site stage's link recipe is generated only after prepare completes;
 # the CSS parser profile is inherited from the immutable paint prerequisite.
 active_link=json.loads((PAINT/'link-command.json').read_text())
 assert any(Path(path).name in ('CSSParser.o','CSSParserInline.o') for path in active_link)
 body=extract(source.read_text(),'Optional<StylePropertyAndName> Parser::convert_to_style_property(');body=body[:body.index('auto value_token_stream')]
 ids=re.findall(r'case PropertyID::(\w+):',body);assert len(ids)==len(set(ids))
 names={property_id(name):name for name in json.loads(PROPERTIES.read_text())}
 # These native-profile extensions are consumed by the real painter, scroll
 # path, and bounded display-list effect player even though the inherited CSS
 # parser whitelist omits them. Keep this list aligned with the runtime's
 # admitted visual effects; adding a CSSOM accessor alone does not admit a
 # property to the upstream parser.
 ids.extend(property_id(name) for name in (
  'overflow-x','overflow-y',
  'border-top-left-radius','border-top-right-radius',
  'border-bottom-right-radius','border-bottom-left-radius',
  'opacity','transform','mix-blend-mode','filter','backdrop-filter'))
 assert all(ident in names for ident in ids)
 return {ident:names[ident] for ident in dict.fromkeys(ids)}
def safe_shorthands(supported):
 data=json.loads(PROPERTIES.read_text());allowed=set(supported.values())
 def leaves(name,trail=()):
  assert name not in trail,'cyclic CSS property metadata'
  children=data[name].get('longhands',[])
  return set().union(*(leaves(child,(*trail,name)) for child in children)) if children else {name}
 return {property_id(name):name for name,item in data.items() if item.get('longhands') and name not in allowed and leaves(name)<=allowed}

def parser(source):
 def replace(sig,new):
  nonlocal source
  old=extract(source,sig);assert source.count(old)==1;source=source.replace(old,new,1)
 for sig,failed in (
  ('ComponentValue Parser::consume_a_component_value(TokenStream<Token>& input)','return ComponentValue { input.consume_a_token() };'),
  ('void Parser::consume_a_component_value_and_do_nothing(TokenStream<Token>& input)','return;'),
 ):
  body=extract(source,sig);i=body.index('{')+1
  replace(sig,body[:i]+'\n NativeInline::DepthGuard guard(native_component_depth);\n if(!native_component_admit(guard,input)){'+failed+'}\n'+body[i:])
 marker='namespace Web::CSS::Parser {';assert source.count(marker)==1
 source=source.replace(marker,marker+'''
// This domain's CSS parser runs on the single native UI event-loop thread.
static unsigned native_component_depth;
static bool native_component_admit(NativeInline::DepthGuard const& guard,TokenStream<Token>& input){
 if(guard && !NativePage::failure)return true;
 if(!guard)NativePage::fail("CSS nesting exceeds native limit");
 while(!input.next_token().is(Token::Type::EndOfFile))input.discard_a_token();
 return false;
}
''',1)
 sig='Optional<StylePropertyAndName> Parser::convert_to_style_property(';body=extract(source,sig);a=body.index('    switch(property->id()) {');b=body.index('    auto value_token_stream',a)
 body=body[:a]+'''    if(!property->is_custom_property()) switch(property->id()) {
#define NATIVE_INLINE_PROPERTY(property,css) case PropertyID::property:
#include "inline_properties.inc"
#include "safe_shorthands.inc"
#undef NATIVE_INLINE_PROPERTY
        break;
    default:printf("LIBWEB|CSS|unsupported-property-ignored\\n");return {};
    }
'''+body[b:];replace(sig,body)
 return '#include "inline_limits.h"\n#include "page_limits.h"\n'+source
