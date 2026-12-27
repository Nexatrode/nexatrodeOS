# SPDX-License-Identifier: BSD-2-Clause
"""Add a cancellable native broker handle to the pinned Requests::Request type."""

from pathlib import Path


def prepare(stage: Path) -> Path:
    request_header = stage / "source/Libraries/LibRequests/Request.h"
    text = request_header.read_text()
    create_marker = "    u64 id() const { return m_request_id; }"
    private_marker = "    Request(RequestClient&, u64 request_id);"
    member_marker = "    WeakPtr<RequestClient> m_client;"
    assert text.count(create_marker) == 1
    assert text.count(private_marker) == 1
    assert text.count(member_marker) == 1
    if "create_native_cancelable" not in text:
        text = text.replace(
            create_marker,
            """    static NonnullRefPtr<Request> create_native_cancelable(Function<bool()> on_stop)
    {
        return adopt_ref(*new Request(move(on_stop)));
    }

""" + create_marker,
        )
        text = text.replace(
            private_marker,
            private_marker + "\n    explicit Request(Function<bool()> on_stop) : m_native_stop(move(on_stop)) { }",
        )
        text = text.replace(member_marker, member_marker + "\n    Function<bool()> m_native_stop; // Native NexatrodeOS transport cancellation.")
        request_header.write_text(text)

    adapter = stage / "NativeRequestAdapter.cpp"
    adapter.write_text("""// SPDX-License-Identifier: BSD-2-Clause
#include <AK/Assertions.h>
#include <LibRequests/Request.h>

namespace Requests {

bool Request::stop()
{
    on_headers_received = nullptr;
    on_finish = nullptr;
    on_certificate_requested = nullptr;
    m_internal_buffered_data = nullptr;
    m_internal_stream_data = nullptr;
    m_mode = Mode::Unknown;

    // The native-sites image does not instantiate Ladybird's desktop
    // RequestClient. Every Request it constructs is broker-backed.
    VERIFY(m_native_stop);
    auto on_stop = move(m_native_stop);
    return on_stop();
}

}
""")
    return adapter
