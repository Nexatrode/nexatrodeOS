// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <AK/FlyString.h>
#include <AK/String.h>
#include <LibWeb/Forward.h>
namespace NativeParser {
bool live(Web::HTML::HTMLParser&);
void created();
void prepared();
AK::String string(u8 const*,size_t);
AK::FlyString identifier(u8 const*,size_t);
void headless(Web::DOM::Document&,Web::DOM::Element&);
}
