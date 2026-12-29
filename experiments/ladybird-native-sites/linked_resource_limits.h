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

// Stylesheets and executable source have separate byte budgets.
inline constexpr size_t linked_bytes = 64 * 1024;
inline constexpr size_t script_bytes = 256 * 1024;
inline constexpr size_t document_script_bytes = 4 * 1024 * 1024;

inline constexpr bool can_append_linked_bytes(size_t current, size_t incoming, size_t limit = linked_bytes)
{
    return current <= limit && incoming <= limit - current;
}

inline constexpr bool admits_linked_bytes(size_t size)
{
    return size <= linked_bytes;
}
}
