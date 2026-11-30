// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <AK/Function.h>
#include <AK/StringView.h>
#include <LibWeb/DOM/Document.h>
namespace NativeHTML {
void parse(Web::DOM::Document&,StringView,bool scripting=true);
char const* try_parse(Web::DOM::Document&,StringView,bool);
unsigned script_count();
void after_parse(Web::DOM::Document&,Function<void(char const*)>);
bool pending(Web::DOM::Document const&);
bool pending();
void cancel(Web::DOM::Document&);
}
