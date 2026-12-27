# SPDX-License-Identifier: BSD-2-Clause
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_abort_profile import adapt_abort


class FetchAbortProfileTest(unittest.TestCase):
    def test_candidate_build_uses_adapted_upstream_controller_abort(self):
        build = (Path(__file__).resolve().parent / "build.py").read_text()
        self.assertIn("fetch_controller_source.write_text(adapt_abort(", build)
        self.assertIn("FetchControllerNativeAbort.cpp", build)

    def test_upstream_abort_stops_and_releases_pending_transport_request(self):
        source = '''#include <LibGC/Heap.h>

void FetchController::set_pending_request(RefPtr<Requests::Request> const& request)
{
    m_pending_request = request;
}

void FetchController::abort(JS::Realm& realm, Optional<JS::Value> error)
{
    m_state = State::Aborted;
    save_abort_reason(realm, error);
}
void FetchController::terminate()
{
    m_state = State::Terminated;
}
'''

        adapted = adapt_abort(source)

        self.assertIn("m_pending_request->stop();", adapted)
        self.assertIn("m_pending_request = nullptr;", adapted)
        self.assertIn("NFETCH|CONTROLLER-ABORT", adapted)
        self.assertIn("NFETCH|CONTROLLER-SET-REQUEST", adapted)
        self.assertIn("save_abort_reason(realm, error);", adapted)
        terminate = adapted.split("m_state = State::Terminated;", 1)[1]
        self.assertIn("auto request = move(m_pending_request);", terminate)
        self.assertIn("request->stop();", terminate)


if __name__ == "__main__":
    unittest.main()
