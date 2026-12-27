// SPDX-License-Identifier: BSD-2-Clause
// Bounded facade over Ladybird's upstream HTML fragment parser.
#include "page_limits.h"
#include <AK/ScopeGuard.h>
#include <AK/Utf16FlyString.h>
#include <LibWeb/DOM/DocumentFragment.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/HTML/Parser/HTMLParser.h>
#include <LibWeb/WebIDL/DOMException.h>

namespace NativeHTML {
Web::WebIDL::ExceptionOr<GC::Ref<Web::DOM::DocumentFragment>> parse_fragment(Web::DOM::Element& context, AK::StringView markup)
{
    auto previous_failure = NativePage::failure;
    NativePage::clear();
    AK::ScopeGuard restore_failure = [&] { NativePage::failure = previous_failure; };
    if (markup.length() > PageLimits::bytes)
        return Web::WebIDL::NotSupportedError::create(context.realm(), "HTML fragment exceeds the native profile limit"_utf16);

    auto children = TRY(Web::HTML::HTMLParser::parse_html_fragment(context, markup));
    if (NativePage::failure)
        return Web::WebIDL::NotSupportedError::create(context.realm(), "HTML fragment exceeds the native profile limit"_utf16);

    auto fragment = context.realm().create<Web::DOM::DocumentFragment>(context.document());
    for (auto& child : children)
        TRY(fragment->append_child(*child));
    return fragment;
}
}
