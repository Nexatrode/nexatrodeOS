import unittest
from pathlib import Path

from csp_worker_profile import prepare_worker


ROOT = Path(__file__).resolve().parents[2]
WORKER = ROOT / "experiments/ladybird-native-network-next/https-worker/src"


class CSPReportWorkerProfileTests(unittest.TestCase):
    def test_profile_adds_bounded_report_post_without_changing_get(self):
        main = prepare_worker((WORKER / "main.rs").read_text())
        http = prepare_worker((WORKER / "http.rs").read_text(), http=True)

        self.assertIn("mod request_validation;", main)
        self.assertIn("upload: NonNull<u8>", main)
        self.assertIn("Command::CspReport", main)
        self.assertIn("request_validation::classify", main)
        self.assertIn("job.url.csp_report_request(body)", main)
        self.assertIn("csp_report_body: Option<alloc::vec::Vec<u8>>", main)
        self.assertIn("CSP_REPORT_BODY_MAX", http)
        self.assertIn("Content-Type: application/csp-report", http)
        self.assertIn("Content-Length: {}", http)
        self.assertIn('"GET {} HTTP/1.1', http)

    def test_profile_is_idempotent_and_fails_closed_on_source_drift(self):
        source = (WORKER / "main.rs").read_text()
        self.assertEqual(prepare_worker(prepare_worker(source)), prepare_worker(source))
        with self.assertRaisesRegex(AssertionError, "worker request validation marker"):
            prepare_worker("fn unrelated() {}")

    def test_cookie_worker_build_installs_report_profile_before_cookie_adaptation(self):
        builder = (WORKER.parents[1] / "cookie_worker_build.py").read_text()
        report_profile = builder.index("prepare_worker(source)")
        cookie_profile = builder.index("mod cookie_header")
        self.assertLess(report_profile, cookie_profile)
        self.assertIn("prepare_worker((worker / 'src/http.rs').read_text(), http=True)", builder)
        self.assertIn("if command_kind == request_validation::Command::CspReport", builder)
        self.assertIn("http_builder_tests", builder)
        self.assertIn("--test", builder)


if __name__ == "__main__":
    unittest.main()
