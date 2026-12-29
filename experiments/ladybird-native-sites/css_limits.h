/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <stddef.h>

namespace NativeCSSLimits {
inline constexpr size_t author_rule_visits = 512;
inline constexpr size_t html_document_rule_visits = 1536;
inline constexpr size_t https_stylesheet_rule_visits = 3072;
inline constexpr size_t constructed_stylesheet_bytes = 64 * 1024;
inline constexpr size_t inline_stylesheet_bytes = 192 * 1024;

inline constexpr bool admits_inline_stylesheet_text(size_t current, size_t incoming)
{
    return current <= inline_stylesheet_bytes && incoming <= inline_stylesheet_bytes - current;
}

inline constexpr bool admits_rules(size_t current, size_t incoming, size_t limit = author_rule_visits)
{
    return current <= limit && incoming <= limit - current;
}
}
