/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <stddef.h>

namespace NativeCSSLimits {
inline constexpr size_t author_rule_visits = 512;

inline constexpr bool admits_rules(size_t current, size_t incoming)
{
    return current <= author_rule_visits && incoming <= author_rule_visits - current;
}
}
