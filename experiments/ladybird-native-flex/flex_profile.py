# SPDX-License-Identifier: BSD-2-Clause
"""Restore upstream flex providers over the verified native inline-style profile."""
import importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
INLINE=ROOT/'experiments/ladybird-native-inline-style';BASE=ROOT/'build/ladybird-native-inline-style'
if str(INLINE) not in sys.path:sys.path.append(str(INLINE))
spec=importlib.util.spec_from_file_location('flex_inline_generator',INLINE/'inline_profile.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
ELEMENT=BASE/'Element.cpp';FORMATTING=ROOT/'build/ladybird-native-forms/profile/FormattingContext.cpp';NATIVE_CSS=ROOT/'experiments/ladybird-native-sites/native_css.cpp'
EXTRA='flex-direction flex-wrap flex-grow flex-shrink flex-basis align-items align-self align-content justify-content row-gap column-gap min-width min-height max-width max-height order box-sizing line-height text-align opacity transform box-shadow'.split()
base_properties=parent.active_properties
def properties():
 from inline_parser_profile import property_id
 return base_properties()|{property_id(name):name for name in EXTRA}
def overlays(element,formatting,css):
 marker='if(display.is_none())return {};';assert element.count(marker)==1
 element=element.replace(marker,marker+'\nif(display.is_flex_inside())return document.heap().allocate<Layout::Box>(document,element,move(style));',1)
 marker='if(type.value()==Type::Block)return make<BlockFormattingContext>(state,layout_mode,as<BlockContainer>(child_box),this);';assert formatting.count(marker)==1
 formatting=formatting.replace(marker,marker+'\nif(type.value()==Type::Flex)return make<FlexFormattingContext>(state,layout_mode,child_box,this);',1)
 marker='!display.is_flow_root_inside()';assert css.count(marker)==1;css=css.replace(marker,marker+' && !display.is_flex_inside()',1)
 marker='        element.set_computed_properties({},style);';assert css.count(marker)==1
 css=css.replace(marker,'''        if(display.is_flex_inside()){
            unsigned depth=1;
            for(auto ancestor=element.parent_element();ancestor;ancestor=ancestor->parent_element()){
                auto properties=ancestor->computed_properties();
                if(properties && properties->display().is_flex_inside())++depth;
            }
            if(!NativeFlex::admit(depth)){NativePage::fail("Flex nesting exceeds native limit");return TraversalDecision::Break;}
        }
'''+marker,1)
 return element,formatting,'#include "flex_limits.h"\n'+css
def prepare(stage):
 # Reuse the checked declaration/parser generator without mutating predecessor files.
 original=parent.active_properties;parent.active_properties=properties
 parent.NAMED=dict(parent.NAMED)
 for css in (*properties().values(),*parent.safe_shorthands(properties()).values()):
  parts=css.split('-');parent.NAMED[parts[0]+''.join(p.capitalize() for p in parts[1:])]=css.replace('-','_')
 try:record=parent.prepare(stage)
 finally:parent.active_properties=original
 element,formatting,css=overlays((stage/'Element.cpp').read_text(),FORMATTING.read_text(),NATIVE_CSS.read_text())
 outputs={stage/'Element.cpp':element,stage/'FormattingContext.cpp':formatting,stage/'NativeCSS.cpp':css,stage/'inline_properties.inc':''.join(f'NATIVE_INLINE_PROPERTY({ident},"{name}")\n' for ident,name in properties().items())}
 for path,text in outputs.items():path.write_text(text)
 for path in (Path(__file__),HERE/'flex_limits.h',FORMATTING,NATIVE_CSS,ELEMENT):record['inputs'][str(path)]=parent.sha(path)
 for path in outputs:record['outputs'][str(path)]=parent.sha(path)
 (stage/'generated-inputs.json').write_text(json.dumps(record,indent=2)+'\n');return record
validate=parent.validate
