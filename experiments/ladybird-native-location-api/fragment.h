// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
#include <LibWeb/WebIDL/ExceptionOr.h>
#include <LibWeb/HTML/StructuredSerializeTypes.h>
#include <LibJS/Runtime/Value.h>
namespace URL { class URL; }
namespace Web::DOM { class Document; }
namespace Web::HTML { class HTMLAnchorElement; }
namespace Web::HTML { class History; }
namespace JS { class Realm; }
namespace NativeHTTPS { bool allowed(URL::URL const&); }
namespace NativeFragments {
void activate_anchor(Web::HTML::HTMLAnchorElement&);
Web::WebIDL::ExceptionOr<void> navigate(Web::DOM::Document&,URL::URL const&,bool replace);
void reload(Web::DOM::Document&);
size_t history_length();
void history_go(Web::DOM::Document&,int delta);
bool history_auto_scroll_restoration();
void set_history_auto_scroll_restoration(bool);
Web::WebIDL::ExceptionOr<void> history_push_replace(Web::DOM::Document&,URL::URL const&,Web::HTML::SerializationRecord&&,bool replace);
Web::WebIDL::ExceptionOr<Web::HTML::SerializationRecord> serialize_history_state(JS::VM&,JS::Value);
Web::WebIDL::ExceptionOr<JS::Value> history_state(JS::Realm&);
}
