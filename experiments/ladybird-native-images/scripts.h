/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibGC/Function.h>
#include <LibWeb/Forward.h>
#include <LibURL/URL.h>
namespace Web::HTML {class Script;}
namespace NativeScripts {
void begin(Web::DOM::Document&);
void parser_created(Web::HTML::HTMLScriptElement&);
void parser_finished(Web::DOM::Document&);
void pump();
void retire();
unsigned pending();
void audit();
bool admit(Web::HTML::HTMLScriptElement&);
bool active(Web::DOM::Document const&);
void error(Web::HTML::HTMLScriptElement&);
using Completion=GC::Function<void(GC::Ptr<Web::HTML::Script>)>;
void fetch(Web::HTML::HTMLScriptElement&,URL::URL,GC::Ref<Completion>);
}
