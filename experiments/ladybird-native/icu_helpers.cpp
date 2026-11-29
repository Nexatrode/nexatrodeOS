/*
 * Copyright (c) 2024-2026, Tim Flynn <trflynn89@ladybird.org>
 * SPDX-License-Identifier: BSD-2-Clause
 */
// Selected conversion helpers from pinned LibUnicode/ICU.cpp. Keeping these
// separate avoids linking the unfinished calendar/formatting service layer.
#include <AK/Utf16View.h>
#include <LibUnicode/ICU.h>
namespace Unicode {
String icu_string_to_string(icu::UnicodeString const& string)
{
    return icu_string_to_string(string.getBuffer(), string.length());
}
String icu_string_to_string(UChar const* string, i32 length)
{
    return MUST(Utf16View { string, static_cast<size_t>(length) }.to_utf8());
}
}
