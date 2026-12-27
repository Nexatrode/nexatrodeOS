# SPDX-License-Identifier: BSD-2-Clause
def adapt_abort(source: str) -> str:
    """Adapt the upstream FetchController abort path for the native request handle."""
    include_marker = '#include <LibGC/Heap.h>'
    assert source.count(include_marker) == 1
    source = source.replace(include_marker, include_marker + '\n#include <stdio.h>', 1)
    marker = "    m_state = State::Aborted;"
    assert source.count(marker) == 1
    cancellation = """    printf("NFETCH|CONTROLLER-ABORT|pending=%u\\n", m_pending_request ? 1 : 0);
    // Upstream currently marks the Fetch controller aborted but leaves the
    // platform request running. The native ResourceLoader returns a
    // cancellable Requests::Request, so stop it as part of the same abort.
    if (m_pending_request) {
        m_pending_request->stop();
        m_pending_request = nullptr;
    }
"""
    source = source.replace(marker, marker + "\n" + cancellation, 1)
    # XHR timeout and open() use terminate(), not abort(). Mark the controller
    # first so a synchronous stop cannot deliver a late successful response.
    terminated = "    m_state = State::Terminated;"
    assert source.count(terminated) == 1
    source = source.replace(terminated, terminated + """
    if (m_pending_request) {
        auto request = move(m_pending_request);
        request->stop();
    }
""", 1)
    pending_marker = "    m_pending_request = request;"
    assert source.count(pending_marker) == 1
    return source.replace(pending_marker, pending_marker + '\n    printf("NFETCH|CONTROLLER-SET-REQUEST|present=%u\\n", request ? 1 : 0);', 1)
