/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Span.h>
#include <AK/StringView.h>
#include <LibURL/URL.h>
namespace NativePackage {
struct Asset{StringView uri,mime;ReadonlyBytes bytes;};
extern Asset const assets[];extern size_t const asset_count;
bool allowed_url(URL::URL const&);
StringView mime_for_path(StringView);
void install();
}
