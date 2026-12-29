/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <stddef.h>

namespace NativeResourceLimits {
inline constexpr unsigned browser_requests = 64;
inline constexpr unsigned worker_requests = 16;
// Leave room for packaged requests and error completions in ResourceLoader.
inline constexpr unsigned loader_requests = browser_requests + 16;
inline constexpr unsigned document_stylesheets = 32;

// Per-resource cap for linked classic scripts and stylesheets. This is large
// enough for ordinary site assets while remaining small and predictable.
inline constexpr size_t linked_bytes = 64 * 1024;

inline constexpr bool can_append_linked_bytes(size_t current, size_t incoming)
{
    return current <= linked_bytes && incoming <= linked_bytes - current;
}

inline constexpr bool admits_linked_bytes(size_t size)
{
    return size <= linked_bytes;
}
}
