/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <stddef.h>

namespace NativeResourceLimits {
inline constexpr unsigned browser_requests = 64;
inline constexpr unsigned worker_requests = 16;
// Leave room for packaged requests and error completions in ResourceLoader.
inline constexpr unsigned loader_requests = browser_requests + 16;
inline constexpr unsigned document_stylesheets = 32;
inline constexpr unsigned document_scripts = 32;

// Packaged stylesheets, HTTPS stylesheets, and executable source have separate budgets.
inline constexpr size_t linked_bytes = 64 * 1024;
inline constexpr size_t https_stylesheet_bytes = 512 * 1024;
inline constexpr size_t document_stylesheet_bytes = 1024 * 1024;
inline constexpr size_t script_bytes = 256 * 1024;
inline constexpr size_t document_script_bytes = 4 * 1024 * 1024;

inline constexpr size_t stylesheet_bytes(bool https)
{
    return https ? https_stylesheet_bytes : linked_bytes;
}

inline constexpr bool can_append_linked_bytes(size_t current, size_t incoming, size_t limit = linked_bytes)
{
    return current <= limit && incoming <= limit - current;
}

inline constexpr bool admits_linked_bytes(size_t size)
{
    return size <= linked_bytes;
}
}

namespace Web::DOM {
class Document;
}

namespace NativeLinks {
bool reserve_stylesheet_source(Web::DOM::Document const&, size_t size, bool https);
}
