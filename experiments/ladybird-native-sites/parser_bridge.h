/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/StringView.h>
#include <AK/Function.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/Parser/HTMLParser.h>
namespace NativeHTML {
void parse(Web::DOM::Document&,StringView,bool scripting=true);
unsigned script_count();
void after_parse(Web::DOM::Document&, AK::Function<void(char const*)>);
bool pending(Web::DOM::Document const&);
bool pending();
void cancel(Web::DOM::Document&);
void attach_streaming(Web::DOM::Document&, Web::HTML::HTMLParser&);
}

namespace NativeHTML {char const* try_parse(Web::DOM::Document&,StringView,bool);}
