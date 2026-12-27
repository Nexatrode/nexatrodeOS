from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-sites"))
from request_cancel_adapter import prepare


class NativeRequestCancellationTest(unittest.TestCase):
    def test_request_adapter_has_one_shot_native_stop_callback(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            request_header = stage / "source/Libraries/LibRequests/Request.h"
            request_header.parent.mkdir(parents=True)
            request_header.write_text('''
    u64 id() const { return m_request_id; }
    Request(RequestClient&, u64 request_id);
    WeakPtr<RequestClient> m_client;
''')
            adapter = prepare(stage)
            header = request_header.read_text()
            implementation = adapter.read_text()

        self.assertIn("create_native_cancelable", header)
        self.assertIn("Function<bool()> m_native_stop", header)
        self.assertIn("VERIFY(m_native_stop)", implementation)
        self.assertIn("auto on_stop = move(m_native_stop)", implementation)
        self.assertNotIn("RequestClient.h", implementation)
        self.assertNotIn("stop_request", implementation)

    def test_resource_loader_cancels_ticket_and_suppresses_late_delivery(self):
        loader = (ROOT / "experiments/ladybird-native-sites/resource_loader_profile.py").read_text()
        self.assertIn("NativeHTTPS::cancel(state->ticket)", loader)
        self.assertIn("if(cancel_state->cancelled)return;", loader)
        self.assertIn("Requests::Request::create_native_cancelable", loader)
        self.assertIn("return ticket?RefPtr<Requests::Request>", loader)

if __name__ == "__main__":
    unittest.main()
