/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibWeb/CSS/StyleScope.h>
namespace NativeCSS {
void install(Web::DOM::Document&, StringView);
void flush(Web::DOM::Document&);
Vector<Web::CSS::MatchingRule> matching(Web::DOM::AbstractElement);
}
