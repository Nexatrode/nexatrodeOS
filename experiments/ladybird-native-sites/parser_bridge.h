/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/StringView.h>
#include <LibWeb/DOM/Document.h>
namespace NativeHTML {
void parse(Web::DOM::Document&,StringView,bool scripting=true);
unsigned script_count();
}

namespace NativeHTML {char const* try_parse(Web::DOM::Document&,StringView,bool);}
