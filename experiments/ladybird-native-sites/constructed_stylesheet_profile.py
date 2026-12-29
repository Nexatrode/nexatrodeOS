# SPDX-License-Identifier: BSD-2-Clause
"""Select upstream CSSOM bindings and retain the native resource boundaries."""

import re


BINDINGS = ('CSSStyleSheet', 'StyleSheet', 'CSSRuleList')


def add_bindings(interfaces, web):
    for name in BINDINGS:
        source = (web / f'CSS/{name}.idl').read_text()
        # Defaults can contain braces, so end at the interface's own closing line.
        interfaces[f'CSS/{name}'] = re.search(r'^interface .*?\{\n(.*?)^};', source, re.M | re.S)[1]
    upstream = (web / 'DOM/DocumentOrShadowRoot.idl').read_text()
    attribute = re.search(r'^\s*(attribute any adoptedStyleSheets;)$', upstream, re.M)[1]
    for name in ('DOM/Document', 'DOM/ShadowRoot'):
        if attribute not in interfaces[name]:
            interfaces[name] += ' ' + attribute


def adapt_window(profile):
    return expose_window_interfaces(profile, BINDINGS)


def expose_window_interfaces(profile, names):
    include = '#include <LibWeb/Bindings/Window.h>'
    installer = 'Bindings::WindowGlobalMixin::initialize(realm,*this);'
    assert profile.count(include) == profile.count(installer) == 1
    profile = profile.replace(include, include + ''.join(f'\n#include <LibWeb/Bindings/{name}.h>' for name in names), 1)
    accessors = '\n'.join(f'''define_intrinsic_accessor("{name}"_utf16_fly_string, JS::Attribute::Configurable, [](auto& realm) -> JS::Value {{
    return &Bindings::ensure_web_constructor<Bindings::{name}Prototype>(realm, "{name}"_fly_string);
}});''' for name in names)
    return profile.replace(installer, installer + '\n' + accessors, 1)


def adapt_stylesheet(source):
    anchor = '    // FIXME: 1. If the origin-clean flag is unset, throw a SecurityError exception.'
    assert source.count(anchor) == 2
    source = source.replace(anchor, '''    if (!is_origin_clean())
        return WebIDL::SecurityError::create(realm(), "This stylesheet is not origin-clean"_utf16);''')
    start = '    // 3. Let parsed rule be the return value of invoking parse a rule with rule.'
    assert source.count(start) == 1
    source = source.replace(start, '''    if (!native_css_text_allowed(rule) || !NativeCSSLimits::admits_rules(m_rules->length(), 1))
        return WebIDL::QuotaExceededError::create(realm(), "Stylesheet exceeds the native CSS limit"_utf16);

''' + start, 1)
    start = '    // 3. Set the disallow modification flag.'
    assert source.count(start) == 1
    source = source.replace(start, '''    if (!native_css_text_allowed(text.bytes_as_string_view())) {
        WebIDL::reject_promise(realm, promise, WebIDL::QuotaExceededError::create(realm, "Stylesheet exceeds the native CSS limit"_utf16));
        return promise;
    }

''' + start, 1)
    start = '    // 2. Let rules be the result of running parse a stylesheet’s contents from text.'
    assert source.count(start) == 1
    source = source.replace(start, '''    if (!native_css_text_allowed(text))
        return WebIDL::QuotaExceededError::create(realm(), "Stylesheet exceeds the native CSS limit"_utf16);

''' + start, 1)
    parse = 'auto rules = CSS::Parser::Parser::create(make_parsing_params(), text).parse_as_stylesheet_contents();'
    assert source.count(parse) == 2
    source = source.replace('        ' + parse, '        ' + parse + '''
        if (!NativeCSSLimits::admits_rules(0, rules.size())) {
            set_disallow_modification(false);
            WebIDL::reject_promise(realm, *promise, WebIDL::QuotaExceededError::create(realm, "Stylesheet exceeds the native rule limit"_utf16));
            return;
        }''', 1)
    source = source.replace('\n    ' + parse, '\n    ' + parse + '''
    if (!NativeCSSLimits::admits_rules(0, rules.size()))
        return WebIDL::QuotaExceededError::create(realm(), "Stylesheet exceeds the native rule limit"_utf16);''', 1)
    source = source.replace('namespace Web::CSS {', '''namespace Web::CSS {

static bool native_css_text_allowed(StringView text)
{
    return NativeCSSLimits::admits_inline_stylesheet_text(0, text.length())
        && !NativeGrid::contains_oversized_repeat(text.characters_without_null_termination(), text.length());
}''', 1)
    return '#include "css_limits.h"\n#include "grid_limits.h"\n#include <LibWeb/WebIDL/QuotaExceededError.h>\n' + source


def adapt_stylesheet_binding(source):
    anchor = '    auto retval = TRY(throw_dom_exception_if_needed(vm, [&] { return impl->css_rules(); }));'
    assert source.count(anchor) == 2
    return '#include <LibWeb/WebIDL/DOMException.h>\n' + source.replace(anchor, '''    if (!impl->is_origin_clean())
        return JS::throw_completion(WebIDL::SecurityError::create(realm, "This stylesheet is not origin-clean"_utf16));
''' + anchor)


def adapt_intrinsics(source, upstream, extract):
    signature = 'WEB_API void Intrinsics::create_web_prototype_and_constructor<CSSRuleListPrototype>(JS::Realm& realm)'
    # Indexed getters give CSSRuleList a generated prototype class with a
    # different initialization ABI from the empty prerequisite binding.
    return source.replace(extract(source, signature), extract(upstream, signature), 1)


def restrict_link_origin_clean(source):
    anchor = '                CSS::StyleSheetList::OriginClean::Yes,'
    assert source.count(anchor) == 1
    return source.replace(anchor, '''                document().origin().is_same_origin(response.url_list().first().origin())
                        || (document().url().scheme() == "resource"sv && response.url_list().first().scheme() == "resource"sv)
                    ? CSS::StyleSheetList::OriginClean::Yes
                    : CSS::StyleSheetList::OriginClean::No,''', 1)


def prepare_observable_array(stage):
    source = stage / 'source/Libraries'
    array = source / 'LibJS/Runtime/Array.h'
    text = array.read_text()
    signature = 'Optional<PropertyDescriptor>* precomputed_get_own_property = nullptr) override final;'
    assert text.count(signature) == 1
    array.write_text(text.replace(signature, signature.removesuffix(' final;') + ';', 1))
    header = source / 'LibWeb/WebIDL/ObservableArray.h'
    text = header.read_text()
    anchor = '    virtual JS::ThrowCompletionOr<bool> internal_delete(JS::PropertyKey const& property_key) override;'
    assert text.count(anchor) == 1
    text = text.replace(anchor, '''    virtual JS::ThrowCompletionOr<bool> internal_define_own_property(JS::PropertyKey const&, JS::PropertyDescriptor&, Optional<JS::PropertyDescriptor>* = nullptr) override;
    virtual JS::ThrowCompletionOr<bool> internal_prevent_extensions() override { return false; }
''' + anchor, 1)
    anchor = '    GC::Ptr<SetAnIndexedValueCallbackHeapFunction> m_on_set_an_indexed_value;'
    assert text.count(anchor) == 1
    header.write_text(text.replace(anchor, '    void did_remove(JS::Value);\n\n' + anchor, 1))


def observable_array_source(stage):
    source = (stage / 'source/Libraries/LibWeb/WebIDL/ObservableArray.cpp').read_text()
    start = source.index('JS::ThrowCompletionOr<bool> ObservableArray::internal_set(')
    candidate = stage / 'profile/AdoptedStylesheetArray.cpp'
    candidate.write_text('#include "linked_resource_limits.h"\n#include <LibGC/RootVector.h>\n'
                         + source[:start] + '#include "adopted_stylesheet_array.inc"\n}\n')
    return candidate


def adopted_stylesheet_source(stage):
    source = (stage / 'source/Libraries/LibWeb/DOM/AdoptedStyleSheets.cpp').read_text()
    for name in ('adopting', 'removing_adopted'):
        anchor = f'        CSS::Invalidation::invalidate_style_after_{name}_style_sheet('
        assert source.count(anchor) == 1
        start = source.index(anchor)
        end = source.index('\n', start)
        source = source[:end] + '\n        document_or_shadow_root.document().set_needs_full_style_update(true);' + source[end:]
    candidate = stage / 'profile/NativeAdoptedStylesheets.cpp'
    candidate.write_text(source)
    return candidate
