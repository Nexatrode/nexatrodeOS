# SPDX-License-Identifier: BSD-2-Clause
"""Checked source selection over pinned upstream declarations and WebIDL."""
import hashlib,importlib.util,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
SITES=ROOT/'build/ladybird-native-sites';LAYOUT=ROOT/'build/ladybird-native-layout'
spec=importlib.util.spec_from_file_location('inline_extract',ROOT/'experiments/ladybird-native-layout/adapt.py');extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(extractor)
extract=extractor.function
NAMED={'color':'color','backgroundColor':'background_color','width':'width','height':'height','display':'display','fontFamily':'font_family','fontSize':'font_size','marginTop':'margin_top','marginRight':'margin_right','marginBottom':'margin_bottom','marginLeft':'margin_left'}
from inline_parser_profile import active_properties,safe_shorthands,parser
for css in (*active_properties().values(),*safe_shorthands(active_properties()).values()):
 parts=css.split('-');NAMED[parts[0]+''.join(p.capitalize() for p in parts[1:])]=css.replace('-','_')

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def replace(text,sig,new):
 old=extract(text,sig);assert text.count(old)==1,sig;return text.replace(old,new,1)
def overlay(element,css,web):
 marker='if(local_name==HTML::AttributeNames::style){NativePage::fail("Inline style attributes are not supported yet");return;}'
 assert element.count(marker)==1
 element='#include "inline_limits.h"\n'+element.replace(marker,'''if(local_name==HTML::AttributeNames::style){
 if(m_inline_style && m_inline_style->is_updating())return;
 if(!NativeInline::text(value_or_empty.bytes_as_string_view().length())){NativePage::fail("Inline style exceeds native text limit");return;}
 auto style=style_for_bindings();style->set_declarations_from_text(value_or_empty);
 set_needs_style_update(true);
}''')
 sig='WebIDL::ExceptionOr<void> Element::set_attribute_for_bindings('
 body=extract(element,sig)
 needle='        qualified_name = qualified_name.to_ascii_lowercase();'
 assert body.count(needle)==1
 body=body.replace(needle,needle+'''

    // Inline event-handler attributes are outside this native execution profile.
    // Reject them instead of retaining script text in the DOM.
    if (qualified_name.bytes_as_string_view().starts_with("on"sv))
        return WebIDL::NotSupportedError::create(realm(), "Native inline event handlers are not supported"_utf16);''',1)
 element=replace(element,sig,body)
 original=(web/'CSS/CSSStyleProperties.cpp').read_text()
 for sig in ('WebIDL::ExceptionOr<void> CSSStyleProperties::set_property(FlyString const&','WebIDL::ExceptionOr<String> CSSStyleProperties::remove_property(FlyString const&','WebIDL::ExceptionOr<void> CSSStyleProperties::set_css_text('):css=replace(css,sig,extract(original,sig))
 # Keep the pinned upstream computed-style resolver. The older bounded
 # profile has only the declaration-list implementation and asserts if a
 # live getComputedStyle() object asks for a property through it.
 sig='Optional<StyleProperty> CSSStyleProperties::get_direct_property('
 css=replace(css,sig,extract(original,sig))
 sig='WebIDL::ExceptionOr<void> CSSStyleProperties::set_property(FlyString const&';body=extract(css,sig);brace=body.index('{')+1
 body=body[:brace]+'''\n if(!NativeInline::name(property_name.bytes_as_string_view().length())){NativePage::fail("Inline property name exceeds native limit");return {};}
'''+body[brace:];css=replace(css,sig,body)
 sig='WebIDL::ExceptionOr<String> CSSStyleProperties::remove_property(FlyString const&';body=extract(css,sig);brace=body.index('{')+1
 body=body[:brace]+'''\n if(!NativeInline::name(property_name.bytes_as_string_view().length())){NativePage::fail("Inline property name exceeds native limit");return String{};}
'''+body[brace:];css=replace(css,sig,body)
 sig='WebIDL::ExceptionOr<void> CSSStyleProperties::set_property_internal(';body=extract(css,sig);brace=body.index('{')+1
 body=body[:brace]+'''\n if(!property.is_custom_property() && !native_inline_supported(property.id()))return {};
 if(!NativeInline::name(property.name().bytes_as_string_view().length())){NativePage::fail("Inline property name exceeds native limit");return {};}
 if(!NativeInline::text(value.length())){NativePage::fail("Inline property value exceeds native text limit");return {};}
'''+body[brace:]
 marker='    if (!component_value_list)';assert body.count(marker)==1
 marker='    if (updated) {';assert body.count(marker)==1
 body=body.replace(marker,marker+'''\n        if(!native_inline_valid(*this)){m_properties.clear();m_custom_properties.clear();NativePage::fail("Inline declarations exceed native storage limit");return {};}
''');css=replace(css,sig,body)
 sig='void CSSStyleProperties::set_declarations_from_text(';body=extract(css,sig);brace=body.index('{')+1
 body=body[:brace]+'''\n if(!NativeInline::text(css_text.length())){NativePage::fail("Inline style exceeds native text limit");return;}
'''+body[brace:];last=body.rindex('}');body=body[:last]+''' if(!native_inline_valid(*this)){m_properties.clear();m_custom_properties.clear();NativePage::fail("Inline declarations exceed native storage limit");}
'''+body[last:];css=replace(css,sig,body)
 sig='WebIDL::ExceptionOr<void> CSSStyleProperties::set_css_text(';body=extract(css,sig);body=body.replace('    update_style_attribute();','    if(NativePage::failure)return {};\n    update_style_attribute();');css=replace(css,sig,body)
 sig='void CSSStyleProperties::invalidate_owners(';body=extract(css,sig);declaration=body[:body.index('{')]
 css=replace(css,sig,declaration+'''{
 if(auto owner=owner_node();owner.has_value()){owner->element().set_needs_style_update(true);return;}
 if(auto rule=parent_rule())if(auto sheet=rule->parent_style_sheet())sheet->invalidate_owners(reason);
}''')
 css='#include "inline_limits.h"\n#include "page_limits.h"\n'+css
 marker='GC_DEFINE_ALLOCATOR(CSSStyleProperties);';assert css.count(marker)==1
 css=css.replace(marker,marker+'''
static bool native_inline_longhand(PropertyID id){switch(id){
#define NATIVE_INLINE_PROPERTY(property,css) case PropertyID::property:return true;
#include "inline_properties.inc"
#undef NATIVE_INLINE_PROPERTY
 default:return false;
}}
static bool native_inline_supported(PropertyID id){if(native_inline_longhand(id))return true;switch(id){
#define NATIVE_INLINE_PROPERTY(property,css) case PropertyID::property:return true;
#include "safe_shorthands.inc"
#undef NATIVE_INLINE_PROPERTY
 default:return false;
}}
static bool native_inline_valid(CSSStyleProperties const& style){
 if(style.custom_property_count()>64)return false;
 for(auto const& property:style.custom_properties())if(!NativeInline::name(property.key.bytes_as_string_view().length()))return false;
 for(auto const& property:style.properties())if(!native_inline_supported(property.property_id))return false;
 auto serialized=style.serialized();return NativeInline::stored(style.properties().size()+style.custom_property_count(),serialized.bytes_as_string_view().length());
}
''')
 sig='String CSSStyleProperties::serialized() const';body=extract(css,sig);needle='            for (auto shorthand : shorthands) {';assert body.count(needle)==1
 body=body.replace(needle,needle+'\n                if(owner_node().has_value() && !native_inline_supported(shorthand))continue;')
 css=replace(css,sig,body)
 generated=(LAYOUT/'generated/LibWeb/CSS/GeneratedCSSStyleProperties.cpp').read_text();prefix=generated[:generated.index('namespace Web::Bindings')]
 named=prefix+'namespace Web::Bindings {\n'
 for name in NAMED.values():
  for sig in (f'WebIDL::ExceptionOr<void> GeneratedCSSStyleProperties::set_{name}(',f'String GeneratedCSSStyleProperties::{name}() const'):named+=extract(generated,sig)+'\n'
 named+='}\n';return element,css,named

def services(original):
 marker='name=="style"sv || '
 assert original.count(marker)==1
 # The native profile's style attribute is parsed by upstream CSSOM, but
 # namespace attributes are not HTML Trusted Types sinks. Keep typed values
 # rejected there because this profile does not implement their conversion.
 old='''    if(name=="style"sv || text.bytes_as_string_view().starts_with("on"sv) || !value.has<Utf16String>())
        return WebIDL::NotSupportedError::create(element.realm(),"Unprovided attribute sink"_utf16);
    return value.get<Utf16String>();'''
 new='''    if (ns.has_value()) {
        if (!value.has<Utf16String>())
            return WebIDL::NotSupportedError::create(element.realm(),"Unprovided namespaced attribute value"_utf16);
        return value.get<Utf16String>();
    }
    if (text.bytes_as_string_view().starts_with("on"sv) || !value.has<Utf16String>())
        return WebIDL::NotSupportedError::create(element.realm(),"Unprovided attribute sink"_utf16);
    return value.get<Utf16String>();'''
 assert original.count(old)==1
 adapted=original.replace(old,new,1)
 # TrustedTypePolicy.cpp already provides the upstream attribute-sink
 # algorithm in the current shared image. Do not relink the older fixture
 # implementation beside it.
 trusted_namespace='namespace Web::TrustedTypes {'
 assert adapted.count(trusted_namespace)==1
 adapted=adapted[:adapted.index(trusted_namespace)]
 mutation_stub='void queue_mutation_observer_microtask(){printf("LIBWEB|DENY|mutation-observers-unprovided\\n");VERIFY_NOT_REACHED();}'
 assert adapted.count(mutation_stub)==1
 # The linked Ladybird MainThreadVM object contains the upstream compound
 # mutation-observer microtask algorithm. Leave this symbol unresolved here so
 # the linker selects that implementation instead of the fixture's deny stub.
 return adapted.replace(mutation_stub,'',1)

def mutation_observer_service(upstream):
 body=extract(upstream,'void queue_mutation_observer_microtask()')
 body=body.replace('auto& vm = main_thread_vm();','auto& vm = HTML::main_thread_event_loop().vm();')
 assert body.count('HTML::main_thread_event_loop().vm()')==1
 return '''#include <LibJS/Runtime/Array.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/Bindings/Event.h>
#include <LibWeb/DOM/Event.h>
#include <LibWeb/DOM/MutationObserver.h>
#include <LibWeb/DOM/Node.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/HTML/HTMLSlotElement.h>
#include <LibWeb/HTML/Scripting/SimilarOriginWindowAgent.h>
#include <LibWeb/WebIDL/AbstractOperations.h>
namespace Web::Bindings {
'''+body+'\n}\n'

def intrinsics(original,generated):
 sig='WEB_API void Intrinsics::create_web_prototype_and_constructor<CSSStyleDeclarationPrototype>'
 return replace(original,sig,extract(generated,sig))

def prepare(stage, *, html_element_methods=''):
 stage.mkdir(exist_ok=True);(stage/'generated/LibWeb/Bindings').mkdir(parents=True,exist_ok=True)
 source=stage/'source'
 if not source.exists():source.symlink_to(SITES/'source',target_is_directory=True)
 for p in (SITES/'generated/LibWeb').iterdir():
  target=stage/'generated/LibWeb'/p.name
  if p.name!='Bindings' and not target.exists():target.symlink_to(p,target_is_directory=p.is_dir())
 spec=importlib.util.spec_from_file_location('inline_binding_generator',ROOT/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 g.STAGE=stage;g.HERE=HERE;g.PROFILES=json.loads((SITES/'binding-profile.json').read_text())['interfaces']
 g.PROFILES['HTML/HTMLElement']='[SameObject, PutForwards=cssText, ImplementedAs=style_for_bindings] readonly attribute CSSStyleProperties style;' + html_element_methods
 g.PROFILES['CSS/CSSStyleDeclaration']='attribute CSSOMString cssText; readonly attribute unsigned long length; getter CSSOMString item(unsigned long index); CSSOMString getPropertyValue(CSSOMString property); CSSOMString getPropertyPriority(CSSOMString property); undefined setProperty(CSSOMString property, [LegacyNullToEmptyString] CSSOMString value, optional [LegacyNullToEmptyString] CSSOMString priority = ""); CSSOMString removeProperty(CSSOMString property);'
 g.PROFILES['CSS/CSSStyleProperties']=' '.join(f'[LegacyNullToEmptyString, ImplementedAs={method}] attribute CSSOMString {name};' for name,method in NAMED.items())
 g.main()
 e,c,n=overlay((ROOT/'experiments/ladybird-native-sites/element.cpp').read_text(),(LAYOUT/'profile/CSSStyleProperties.cpp').read_text(),SITES/'source/Libraries/LibWeb')
 outputs={stage/'CSSParser.cpp':parser((ROOT/'build/ladybird-native-paint/profile/CSSParser.cpp').read_text()),stage/'Element.cpp':e,stage/'CSSStyleProperties.cpp':c,stage/'NamedStyles.cpp':n,stage/'StyleServices.cpp':services((ROOT/'experiments/ladybird-native-layout/headless_services.cpp').read_text()),stage/'MutationObserverService.cpp':mutation_observer_service((SITES/'source/Libraries/LibWeb/Bindings/MainThreadVM.cpp').read_text()),stage/'StyleIntrinsics.cpp':intrinsics((LAYOUT/'profile/Intrinsics.cpp').read_text(),(stage/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text())}
 shorthand_text='// Generated from full transitive CSS property metadata.\n'+''.join(f'NATIVE_INLINE_PROPERTY({ident},"{name}")\n' for ident,name in safe_shorthands(active_properties()).items())
 outputs[stage/'safe_shorthands.inc']=shorthand_text
 for path,text in outputs.items():path.write_text(text)
 inputs=[Path(__file__),HERE/'inline_parser_profile.py',ROOT/'build/ladybird-native-paint/profile/CSSParser.cpp',ROOT/'experiments/ladybird-native-paint/build.py',SITES/'source/Libraries/LibWeb/CSS/Properties.json',SITES/'source/Libraries/LibWeb/Bindings/MainThreadVM.cpp',ROOT/'experiments/ladybird-native-layout/headless_services.cpp',LAYOUT/'profile/Intrinsics.cpp',stage/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp',ROOT/'experiments/ladybird-native-sites/element.cpp',LAYOUT/'profile/CSSStyleProperties.cpp',SITES/'source/Libraries/LibWeb/CSS/CSSStyleProperties.cpp',LAYOUT/'generated/LibWeb/CSS/GeneratedCSSStyleProperties.cpp',ROOT/'experiments/ladybird-native-layout/generate.py',ROOT/'experiments/ladybird-native-layout/adapt.py',SITES/'binding-profile.json',ROOT/'build/ladybird-native-dom/host-tools/bin/BindingsGenerator']
 inputs += list((stage/'idl').rglob('*.idl'))
 generated=list(outputs)+[stage/'binding-profile.json']+[stage/'generated/LibWeb/Bindings'/(name+'.cpp') for name in ('HTMLElement','CSSStyleDeclaration','CSSStyleProperties')]+list((stage/'generated/LibWeb/Bindings').glob('*.h'))
 record=dict(inputs={str(p):sha(p) for p in inputs},outputs={str(p):sha(p) for p in generated})
 (stage/'generated-inputs.json').write_text(json.dumps(record,indent=2)+'\n');return record

def validate(stage):
 r=json.loads((stage/'generated-inputs.json').read_text())
 for group in ('inputs','outputs'):
  for path,digest in r[group].items():assert sha(Path(path))==digest,path
 return r
