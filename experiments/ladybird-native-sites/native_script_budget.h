/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <LibWeb/Forward.h>
#include <stddef.h>

namespace NativeScripts {
// Account source before handing it to LibJS. Failed parses consume budget too.
bool reserve_external_source(Web::DOM::Document const&, size_t);
}
