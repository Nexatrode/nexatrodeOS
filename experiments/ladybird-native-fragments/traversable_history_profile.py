# SPDX-License-Identifier: BSD-2-Clause
"""Use upstream traversable-history behavior with the native viewport factory."""

from adapt import masked


def definition(source, signature):
    code = masked(source)
    start = source.index(signature)
    opening = code.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        if code[end] == "{":
            depth += 1
        elif code[end] == "}":
            depth -= 1
        end += 1
    return source[start:end]


def emit(upstream_source, viewport_source):
    upstream = upstream_source.read_text()
    viewport = viewport_source.read_text()
    factory = definition(
        viewport,
        "GC::Ref<TraversableNavigable> TraversableNavigable::create_native_layout_viewport(",
    )
    assert "m_session_history_entries.append(*entry)" in factory
    return upstream + "\nnamespace Web::HTML {\n" + factory + "\n}\n"
