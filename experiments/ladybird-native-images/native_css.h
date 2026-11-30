/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibWeb/CSS/StyleScope.h>
namespace NativeCSS {
void install(Web::DOM::Document&, StringView);
void flush(Web::DOM::Document&);
void install_ua(Web::DOM::Document&,StringView);
Vector<Web::CSS::MatchingRule> matching(Web::DOM::AbstractElement,Web::CSS::CascadeOrigin=Web::CSS::CascadeOrigin::Author);
}
