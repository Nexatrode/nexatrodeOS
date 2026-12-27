/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <LibGC/Function.h>
#include <LibWeb/HTML/Scripting/Script.h>
#include <LibWeb/Forward.h>
#include <LibURL/URL.h>

namespace Web::DOM { class Document; }

namespace NativeModules {
void install(Web::DOM::Document&);
using ExternalScriptCompletion = GC::Function<void(GC::Ptr<Web::HTML::Script>)>;
void fetch_external(Web::HTML::HTMLScriptElement&, URL::URL, GC::Ref<ExternalScriptCompletion>);
}
