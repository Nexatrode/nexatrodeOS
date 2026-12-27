"""Idempotent temporary diagnostics for upstream Fetch PendingResponse."""


def instrument_pending_response(source: str) -> str:
    # The upstream checkout is staged in place and may be rebuilt repeatedly.
    # Remove only diagnostics owned by this adapter before applying them again,
    # otherwise each build adds another printf to run_callback and can flood
    # the serial console enough to perturb async Fetch timing.
    lines = [
        line for line in source.splitlines()
        if line.strip() != "#include <stdio.h>"
        and 'printf("NFETCH|PENDING|' not in line
    ]
    text = "\n".join(lines) + "\n"
    include = "#include <LibWeb/Platform/EventLoopPlugin.h>"
    assert text.count(include) == 1, "PendingResponse event-loop include changed upstream"
    text = text.replace(include, include + "\n#include <stdio.h>", 1)

    hooks = (
        (
            "    m_callback = GC::create_function(heap(), move(callback));\n    if (m_response)\n",
            "    m_callback = GC::create_function(heap(), move(callback));\n"
            '    printf("NFETCH|PENDING|when-loaded|resolved=%u\\n",m_response?1:0);\n'
            "    if (m_response)\n",
        ),
        (
            "    m_response = response;\n    if (m_callback)\n",
            "    m_response = response;\n"
            '    printf("NFETCH|PENDING|resolve|has-callback=%u\\n",m_callback?1:0);\n'
            "    if (m_callback)\n",
        ),
        (
            "void PendingResponse::run_callback()\n{\n    VERIFY(m_callback);\n    VERIFY(m_response);\n",
            "void PendingResponse::run_callback()\n{\n    VERIFY(m_callback);\n    VERIFY(m_response);\n"
            '    printf("NFETCH|PENDING|deferred-callback-queued\\n");\n',
        ),
        (
            "        VERIFY(m_callback);\n        VERIFY(m_response);\n        m_callback->function()(*m_response);\n",
            "        VERIFY(m_callback);\n        VERIFY(m_response);\n"
            '        printf("NFETCH|PENDING|deferred-callback-entered\\n");\n'
            "        m_callback->function()(*m_response);\n",
        ),
    )
    for before, after in hooks:
        assert text.count(before) == 1, "PendingResponse callback hook changed upstream"
        text = text.replace(before, after, 1)

    assert text.count("#include <stdio.h>") == 1
    for marker in (
        "when-loaded|resolved=", "resolve|has-callback=",
        "deferred-callback-queued", "deferred-callback-entered",
    ):
        assert text.count(f'printf("NFETCH|PENDING|{marker}') == 1, marker
    return text
