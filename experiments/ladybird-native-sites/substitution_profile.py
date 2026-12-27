#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Bound upstream CSS variable substitution depth for the native profile."""

MAX_SUBSTITUTION_CONTEXTS = 32


def adapt(source: str) -> str:
    marker = "    m_contexts.append(context);"
    assert source.count(marker) == 1, "upstream substitution guard changed"
    bounded = f'''    // The native CSS profile bounds nested var()/fallback expansion. Reject
    // the first context beyond the limit without storing its stack reference;
    // the caller returns immediately for an invalid context, before ScopeGuard.
    constexpr size_t max_substitution_contexts = {MAX_SUBSTITUTION_CONTEXTS};
    if (m_contexts.size() >= max_substitution_contexts) {{
        context.is_cyclic = true;
        return;
    }}
    m_contexts.append(context);'''
    return source.replace(marker, bounded, 1)
