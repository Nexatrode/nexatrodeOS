# SPDX-License-Identifier: BSD-2-Clause
"""Bind Ladybird's History WebIDL object to NexatrodeOS's bounded navigator.

The current platform owns document loading, scroll restoration and a bounded
history stack. Calling upstream History.cpp wholesale reaches through
TraversableNavigable into services that this profile does not provide. Keep
the real upstream History object and WebIDL bindings, but route the API methods
through that native navigation boundary.
"""


def emit(_source, _stage):
    return r'''#include "fragment.h"
#include <LibJS/Runtime/Realm.h>
#include <LibWeb/Bindings/History.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/History.h>
#include <LibWeb/HTML/Window.h>
#include <LibWeb/WebIDL/DOMException.h>
#include <LibURL/Parser.h>

namespace Web::HTML {

GC_DEFINE_ALLOCATOR(History);

GC::Ref<History> History::create(JS::Realm& realm)
{
    return realm.create<History>(realm);
}

History::History(JS::Realm& realm)
    : PlatformObject(realm)
{
}

History::~History() = default;

void History::initialize(JS::Realm& realm)
{
    WEB_SET_PROTOTYPE_FOR_INTERFACE(History);
    Base::initialize(realm);
}

void History::visit_edges(Cell::Visitor& visitor)
{
    Base::visit_edges(visitor);
    visitor.visit(m_state);
}

WebIDL::ExceptionOr<void> History::push_state(JS::Value data, String const&, Optional<String> const& url)
{
    return shared_history_push_replace_state(data, url, HistoryHandlingBehavior::Push);
}

WebIDL::ExceptionOr<void> History::replace_state(JS::Value data, String const&, Optional<String> const& url)
{
    return shared_history_push_replace_state(data, url, HistoryHandlingBehavior::Replace);
}

WebIDL::ExceptionOr<u64> History::length() const
{
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot read history for an inactive document."_utf16);
    return static_cast<u64>(NativeFragments::history_length());
}

WebIDL::ExceptionOr<JS::Value> History::state() const
{
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot read history for an inactive document."_utf16);
    return NativeFragments::history_state(realm());
}

JS::Value History::unsafe_state() const
{
    return m_state;
}

WebIDL::ExceptionOr<void> History::delta_traverse(WebIDL::Long delta)
{
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot traverse history for an inactive document."_utf16);
    NativeFragments::history_go(document, delta);
    return {};
}

WebIDL::ExceptionOr<void> History::go(WebIDL::Long delta)
{
    return delta_traverse(delta);
}

WebIDL::ExceptionOr<void> History::back()
{
    return delta_traverse(-1);
}

WebIDL::ExceptionOr<void> History::forward()
{
    return delta_traverse(1);
}

WebIDL::ExceptionOr<Bindings::ScrollRestoration> History::scroll_restoration() const
{
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot read scroll restoration for an inactive document."_utf16);
    return NativeFragments::history_auto_scroll_restoration()
        ? Bindings::ScrollRestoration::Auto
        : Bindings::ScrollRestoration::Manual;
}

WebIDL::ExceptionOr<void> History::set_scroll_restoration(Bindings::ScrollRestoration mode)
{
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot change scroll restoration for an inactive document."_utf16);
    NativeFragments::set_history_auto_scroll_restoration(mode == Bindings::ScrollRestoration::Auto);
    return {};
}

WebIDL::ExceptionOr<void> History::shared_history_push_replace_state(JS::Value data, Optional<String> const& url, HistoryHandlingBehavior handling)
{
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot update history for an inactive document."_utf16);

    auto new_url = document.url();
    if (url.has_value() && !url->is_empty()) {
        auto parsed = URL::Parser::basic_parse(url->to_byte_string(), document.url());
        if (!parsed.has_value() || !can_have_its_url_rewritten(document, parsed.value()))
            return WebIDL::SecurityError::create(realm(), "Cannot update history to an incompatible URL."_utf16);
        new_url = parsed.release_value();
    }

    auto serialized_state = TRY(NativeFragments::serialize_history_state(vm(), data));
    TRY(NativeFragments::history_push_replace(document, new_url, move(serialized_state), handling == HistoryHandlingBehavior::Replace));
    m_state = TRY(NativeFragments::history_state(realm()));
    return {};
}

bool can_have_its_url_rewritten(DOM::Document const& document, URL::URL const& target_url)
{
    auto const& document_url = document.url();
    if (target_url.scheme() != document_url.scheme()
        || target_url.username() != document_url.username()
        || target_url.password() != document_url.password()
        || target_url.host() != document_url.host()
        || target_url.port() != document_url.port())
        return false;
    if (target_url.scheme() == "http"sv || target_url.scheme() == "https"sv)
        return true;
    if (target_url.scheme() == "file"sv)
        return target_url.paths() == document_url.paths();
    return target_url.paths() == document_url.paths() && target_url.query() == document_url.query();
}

}
'''
