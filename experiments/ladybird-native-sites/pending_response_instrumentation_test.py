import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pending_response_instrumentation import instrument_pending_response


SOURCE = '''#include <LibWeb/Platform/EventLoopPlugin.h>

namespace Web::Fetch::Fetching {
void PendingResponse::when_loaded(Callback callback)
{
    m_callback = GC::create_function(heap(), move(callback));
    if (m_response)
        run_callback();
}

void PendingResponse::resolve(GC::Ref<Infrastructure::Response> response)
{
    m_response = response;
    if (m_callback)
        run_callback();
}

void PendingResponse::run_callback()
{
    VERIFY(m_callback);
    VERIFY(m_response);
    Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(heap(), [this] {
        VERIFY(m_callback);
        VERIFY(m_response);
        m_callback->function()(*m_response);
        m_request->remove_pending_response({}, *this);
    }));
}
}
'''


class PendingResponseInstrumentationTest(unittest.TestCase):
    def test_reapplying_adapter_does_not_duplicate_diagnostics(self):
        once = instrument_pending_response(SOURCE)
        twice = instrument_pending_response(once)
        self.assertEqual(once, twice)
        self.assertEqual(twice.count('printf("NFETCH|PENDING|deferred-callback-queued'), 1)
        self.assertEqual(twice.count('printf("NFETCH|PENDING|deferred-callback-entered'), 1)


if __name__ == "__main__":
    unittest.main()
