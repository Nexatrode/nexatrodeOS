#!/usr/bin/env python3
"""Explicit headless CSS boundaries; retain upstream parsing/cascade/computation."""
import re
from prepare import ROOT,STAGE
from adapt import function
from extend import patch

def main():
    web=STAGE/'source/Libraries/LibWeb';p=STAGE/'profile';base=ROOT/'build/ladybird-native-html-dom/profile'
    # This milestone admits ordinary, unnested style rules only. Unsupported
    # resource-bearing at-rules never get constructed or start a fetch.
    rule=(web/'CSS/Parser/RuleParsing.cpp').read_text()
    signature='GC::Ptr<CSSRule> Parser::convert_to_rule(Rule const& rule, Nested nested)'
    rule=patch(rule,signature,'''return rule.visit(
    [](AtRule const&) -> GC::Ptr<CSSRule> {printf("LIBWEB|CSS|unsupported-at-rule-ignored\\n");return {};},
    [this,nested](QualifiedRule const& qualified) -> GC::Ptr<CSSRule> {return convert_to_style_rule(qualified,nested);});''')
    a=rule.index('    GC::RootVector<GC::Ref<CSSRule>> child_rules;',rule.index('Parser::convert_to_style_rule('));b=rule.index('    auto nested_rules = ',a)
    rule=rule[:a]+'''    if(!qualified_rule.child_rules.is_empty()) {printf("LIBWEB|CSS|unsupported-nesting-ignored\\n");return {};}
    GC::RootVector<GC::Ref<CSSRule>> child_rules;
'''+rule[b:]
    (p/'RuleParsing.cpp').write_text(rule)
    parser=(web/'CSS/Parser/Parser.cpp').read_text()
    sig='GC::RootVector<GC::Ref<CSSRule>> Parser::convert_rules('
    original=function(parser,sig)
    a=original.index('        switch (rule->type()) {');b=a+original[a:].index('{')+1;depth=1
    while depth:
        if original[b]=='{':depth+=1
        if original[b]=='}':depth-=1
        b+=1
    parser=parser.replace(original,original[:a]+'        VERIFY(rule->type()==CSSRule::Type::Style);'+original[b:])
    sig='Optional<StylePropertyAndName> Parser::convert_to_style_property(Declaration const& declaration)'
    original=function(parser,sig)
    marker='    auto value_token_stream = TokenStream(declaration.value);'
    assert marker in original
    allowed='''    switch(property->id()) {
    case PropertyID::Color:case PropertyID::BackgroundColor:
    case PropertyID::FontFamily:case PropertyID::FontSize:
    case PropertyID::Width:case PropertyID::Height:case PropertyID::Display:
    case PropertyID::Overflow:case PropertyID::OverflowX:case PropertyID::OverflowY:
    case PropertyID::MarginTop:case PropertyID::MarginRight:
    case PropertyID::MarginBottom:case PropertyID::MarginLeft:
        break;
    default:printf("LIBWEB|CSS|unsupported-property-ignored\\n");return {};
    }
'''
    parser=parser.replace(original,original.replace(marker,allowed+marker))
    marker='    if (property->is_custom_property())'
    assert marker in parser
    parser=parser.replace(marker,'''    if(value.value()->is_unresolved()) {printf("LIBWEB|CSS|unsupported-substitution-ignored\\n");return {};}
'''+marker,1)
    (p/'CSSParser.cpp').write_text(parser)
    (p/'PropertyParsing.cpp').write_text((web/'CSS/Parser/PropertyParsing.cpp').read_text())
    # Typed OM is a separate JavaScript API, not needed for CSS parsing or
    # computation. Do not pull its Window/geometry services through vtables.
    for source in (web/'CSS/StyleValues').glob('*.cpp'):
        text=source.read_text()
        matches=list(re.finditer(r'^[^\n]*\b(?:\w+::)+reify\([^\n]*\) const\n\{',text,re.M))
        for match in reversed(matches):
            signature=match.group().split('\n{')[0]
            text=patch(text,signature,'printf("LIBWEB|DENY|CSS-Typed-OM-unprovided\\n");VERIFY_NOT_REACHED();')
        if matches:
            text=re.sub(r'#include "([^"/]+)"',r'#include <LibWeb/CSS/StyleValues/\1>',text)
            (p/('Value-'+source.name)).write_text(text)
    css=(base/'CSSStyleSheet.cpp').read_text()
    css=patch(css,'void CSSStyleSheet::recalculate_rule_caches()','''invalidate_shared_style_cache();m_default_namespace_rule=nullptr;m_namespace_rules.clear();m_import_rules.clear();
for(size_t i=0;i<m_rules->length();++i)VERIFY(m_rules->item(i)->type()==CSSRule::Type::Style);''')
    css=patch(css,'void CSSStyleSheet::invalidate_owners(','VERIFY(m_owning_documents_or_shadow_roots.is_empty());m_did_match={};invalidate_shared_style_cache();')
    (p/'CSSStyleSheet.cpp').write_text(css)
    properties=(web/'CSS/CSSStyleProperties.cpp').read_text()
    sig='Optional<StyleProperty> CSSStyleProperties::get_direct_property('
    original=function(properties,sig)
    a=original.index('    if (is_computed()) {');b=original.index('    if (property_name_and_id.is_custom_property())',original.index('    if (is_computed()) {')+1)
    # Select the tail following the entire computed branch, not its nested
    # custom-property query. This native profile has no resolved CSSOM object.
    b=original.rindex('    if (property_name_and_id.is_custom_property())')
    properties=properties.replace(original,original[:a]+'    VERIFY(!is_computed());\n'+original[b:])
    sig='Optional<StyleProperty const&> CSSStyleProperties::custom_property('
    properties=patch(properties,sig,'VERIFY(!is_computed());return m_custom_properties.get(custom_property_name);')
    for sig in ('WebIDL::ExceptionOr<void> CSSStyleProperties::set_property(FlyString const&',
                'WebIDL::ExceptionOr<String> CSSStyleProperties::remove_property(FlyString const&',
                'WebIDL::ExceptionOr<void> CSSStyleProperties::set_property_style_value(',
                'WebIDL::ExceptionOr<void> CSSStyleProperties::set_css_text('):
        properties=patch(properties,sig,'return WebIDL::NotSupportedError::create(realm(),"CSSOM mutation unavailable in this native profile"_utf16);')
    (p/'CSSStyleProperties.cpp').write_text(properties)
    lengths=(web/'CSS/Length.cpp').read_text()
    lengths=lengths.replace('.viewport_rect = element.element().navigable()->viewport_rect(),','.viewport_rect = CSSPixelRect {0,0,800,600},')
    lengths=patch(lengths,'Length::ResolutionContext Length::ResolutionContext::for_layout_node(','printf("LIBWEB|DENY|CSS-layout-context-unprovided\\n");VERIFY_NOT_REACHED();')
    (p/'Length.cpp').write_text(lengths)
    # Preserve real core cascade and inheritance code; supply a bounded native
    # stylesheet host rather than requiring the rendering/navigation subsystem.
    style=(web/'CSS/StyleComputer.cpp').read_text()
    style='#include "native_css.h"\n'+style
    style=style.replace('is<HTML::HTMLHtmlElement>(abstract_element->element())','&abstract_element->element()==document().document_element()').replace('is<HTML::HTMLHtmlElement>(abstract_element.element())','&abstract_element.element()==document().document_element()')
    sig='GC::Ptr<ComputedProperties> StyleComputer::compute_style_impl(DOM::AbstractElement abstract_element, ComputeStyleMode mode, Optional<bool&> did_change_custom_properties, StyleScope const& style_scope) const'
    style=patch(style,sig,'''VERIFY(mode==ComputeStyleMode::Normal && !abstract_element.pseudo_element().has_value());
auto rules=NativeCSS::matching(abstract_element);
Vector<ScopedMatchingRule> scoped;
for(auto const& rule:rules)scoped.append(ScopedMatchingRule{.rule=&rule});
auto cascade=document().heap().allocate<CascadedProperties>();
cascade_declarations(cascade,abstract_element,scoped,CascadeOrigin::Author,Important::No,{});
cascade_declarations(cascade,abstract_element,scoped,CascadeOrigin::Author,Important::Yes,{});
return compute_properties(abstract_element,cascade);''')
    # Custom properties, animation clocks and transitions need later services.
    style=patch(style,'void StyleComputer::compute_custom_properties(ComputedProperties&, DOM::AbstractElement abstract_element) const','VERIFY(!abstract_element.custom_property_data());')
    sig='GC::Ref<ComputedProperties> StyleComputer::compute_properties(DOM::AbstractElement abstract_element, CascadedProperties& cascaded_properties) const'
    body=function(style,sig)
    a=body.index('    // Add or modify CSS-defined animations');b=body.index('    // Run automatic box type transformations',a)
    body=body[:a]+'''    VERIFY(!abstract_element.element().has_css_defined_animations());
'''+body[b:]
    a=body.index('    // Transition declarations [css-transitions-1]');b=body.index('    return computed_style;',a)
    body=body[:a]+body[b:]
    style=style.replace(function(style,sig),body)
    style=patch(style,'RefPtr<StyleValue const> StyleComputer::recascade_font_size_if_needed(','''auto family=cascaded_properties.property(PropertyID::FontFamily);
if(family && is_monospace(*family)){printf("LIBWEB|DENY|CSS-monospace-unprovided\\n");VERIFY_NOT_REACHED();}
return nullptr;''')
    style=style.replace('    m_ancestor_filter = make<CountingBloomFilter<u8, 14>>();','    m_viewport_rect={0,0,800,600};\n    m_ancestor_filter = make<CountingBloomFilter<u8, 14>>();')
    (p/'StyleComputer.cpp').write_text(style)
    values=(web/'CSS/Parser/ValueParsing.cpp').read_text()
    sig='NonnullRefPtr<StyleValue const> Parser::resolve_unresolved_style_value(ParsingParams const& context'
    values=patch(values,sig,'printf("LIBWEB|DENY|CSS-substitution-unprovided\\n");VERIFY_NOT_REACHED();')
    for signature in ('RefPtr<AbstractImageStyleValue const> Parser::parse_image_value(TokenStream<ComponentValue>& tokens, AllowImageSet allow_image_set)', 'RefPtr<StyleValue const> Parser::parse_basic_shape_value(TokenStream<ComponentValue>& tokens)'):
        values=patch(values,signature,'return nullptr; // No images/shapes in the native headless profile.')
    (p/'ValueParsing.cpp').write_text(values)
    # The font provider has one actual embedded face. Use it as the native
    # fallback; font loading, variations and shaping remain outside this test.
    font=(web/'CSS/FontComputer.cpp').read_text().replace('#include "FontComputer.h"','#include <LibWeb/CSS/FontComputer.h>')
    sig='NonnullRefPtr<Gfx::FontCascadeList const> FontComputer::compute_font_for_style_values_impl(StyleValue const& font_family, CSSPixels const& font_size, int slope, double font_weight, Percentage const& font_width, FontOpticalSizing font_optical_sizing, HashMap<FlyString, double> const& font_variation_settings, FontFeatureData const& font_feature_data) const'
    font=patch(font,sig,'''VERIFY(slope==0 && font_weight==400 && font_width.value()==100 && font_variation_settings.is_empty());
auto list=Gfx::FontCascadeList::create();
auto fallback_font=Platform::FontPlugin::the().default_font(font_size.to_float()*0.75f);
list->add(*fallback_font);
list->set_last_resort_font(*fallback_font);
return list;''')
    (p/'FontComputer.cpp').write_text(font)
    # Unsupported UI-state pseudo-classes must fail explicitly. Keep the
    # upstream structural predicate bodies and selector traversal unchanged.
    selector=(web/'CSS/SelectorEngine.cpp').read_text()
    sig='static inline bool matches_pseudo_class('
    original=function(selector,sig)
    begin=original.index('    switch (pseudo_class.type) {')
    cases=list(re.finditer(r'^    case CSS::PseudoClass::(\w+):',original,re.M))
    allowed={'Root','FirstChild','LastChild','OnlyChild','Empty','FirstOfType','LastOfType','OnlyOfType'}
    selected=[]
    for i,case in enumerate(cases):
        if case.group(1) in allowed:
            end=cases[i+1].start() if i+1<len(cases) else original.rindex('    }')
            selected.append(original[case.start():end])
    assert len(selected)==len(allowed)
    body=original[:begin]+'    switch(pseudo_class.type) {\n'+''.join(selected)+'''    default:printf("LIBWEB|DENY|CSS-pseudo-class-unprovided\\n");VERIFY_NOT_REACHED();
    }
}'''
    selector=selector.replace(original,body)
    selector=selector.replace('return is<HTML::HTMLHtmlElement>(target.element());','return target.document().document_element()==&target.element();')
    selector=patch(selector,'static Optional<PseudoElementTransitionResult> pseudo_element_transition_target(','printf("LIBWEB|DENY|CSS-pseudo-elements-unprovided\\n");VERIFY_NOT_REACHED();')
    (p/'SelectorEngine.cpp').write_text(selector)
    helper=(web/'CSS/Parser/Helpers.cpp').read_text()
    # The public helpers require a supplied native realm; do not create a Window
    # as a side effect of parsing a stylesheet.
    helper=patch(helper,'GC::Ref<JS::Realm> internal_css_realm()','printf("LIBWEB|DENY|implicit-CSS-realm\\n");VERIFY_NOT_REACHED();')
    (p/'CSSHelpers.cpp').write_text(helper)
    doc=(base/'Document.cpp').read_text()
    doc=patch(doc,'void Document::update_style()','NativeCSS::flush(*this);')
    (p/'Document.cpp').write_text('#include "native_css.h"\n'+doc)
    el=(base/'Element.cpp').read_text()
    el=el.replace('VERIFY(!m_computed_properties && !unsafe_layout_node());','VERIFY(!unsafe_layout_node());')
    el=el.replace('VERIFY(!m_computed_properties && !old_root.is_shadow_root());','VERIFY(!old_root.is_shadow_root());m_computed_properties=nullptr;')
    el=patch(el,'void Element::set_computed_properties(','''VERIFY(!pseudo_element_type.has_value());m_computed_properties=style;computed_properties_changed();''')
    (p/'Element.cpp').write_text(el)
    abstract=(web/'DOM/AbstractElement.cpp').read_text()
    abstract=patch(abstract,'GC::Ptr<CSS::CSSStyleProperties const> AbstractElement::inline_style() const','VERIFY(!m_pseudo_element.has_value());return m_element->inline_style();')
    abstract=patch(abstract,'CSS::CountersSet& AbstractElement::ensure_counters_set()','VERIFY(!m_pseudo_element.has_value());return m_element->ensure_counters_set();')
    (p/'AbstractElement.cpp').write_text(abstract)
    loop=(base/'HTMLLoop.cpp').read_text()
    marker='    perform_a_microtask_checkpoint();'
    assert marker in loop
    loop=loop.replace(marker,marker+'''
    for(auto& document:m_documents)if(document)NativeCSS::flush(*document);
''')
    (p/'HTMLLoop.cpp').write_text('#include "native_css.h"\n'+loop)
if __name__=='__main__':main()
