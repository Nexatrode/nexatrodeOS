from pathlib import Path
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rust_build import objects_to_append, restore_libweb_ffi_headers, unique_jobs, validate_ffi_headers


class RustBuildHeaderTest(unittest.TestCase):
    def test_checks_css_and_html_parser_exports_in_parser_header(self):
        with tempfile.TemporaryDirectory() as temporary:
            generated = Path(temporary) / "generated/LibWeb"
            parser = generated / "HTML/Parser"
            parser.mkdir(parents=True)
            (generated / "RustFFI.h").write_text("void rust_css_tokenize();\n")
            (parser / "RustFFI.h").write_text("bool rust_detect_encoding();\n")

            validate_ffi_headers(generated)

    def test_restores_libweb_headers_after_shared_output_was_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "target"
            crate_out = target / "aarch64-nexatrode/release/build/libweb_rust/build-hash/out"
            (crate_out / "HTML/Parser").mkdir(parents=True)
            (crate_out / "RustFFI.h").write_text("void rust_css_tokenize();\n")
            (crate_out / "HTML/Parser/RustFFI.h").write_text("bool rust_detect_encoding();\n")
            generated = Path(temporary) / "generated/LibWeb"
            generated.mkdir(parents=True)
            (generated / "RustFFI.h").write_text("/* overwritten by libjs_rust */\n")

            restore_libweb_ffi_headers(target, generated)

            self.assertIn("rust_css_tokenize", (generated / "RustFFI.h").read_text())
            self.assertIn("rust_detect_encoding", (generated / "HTML/Parser/RustFFI.h").read_text())

    def test_removes_repeated_job_when_name_and_source_match(self):
        source = Path("upstream.cpp")
        self.assertEqual(unique_jobs([("Window", source), ("Window", source)]), [("Window", source)])

    def test_rejects_job_name_reused_for_a_different_source(self):
        with self.assertRaisesRegex(ValueError, "Window"):
            unique_jobs([("Window", Path("upstream.cpp")), ("Window", Path("adapter.cpp"))])

    def test_treats_equivalent_parent_relative_sources_as_the_same_job(self):
        self.assertEqual(
            unique_jobs([("Header", Path("source/Header.cpp")), ("Header", Path("source/LibWeb/../Header.cpp"))]),
            [("Header", Path("source/Header.cpp"))],
        )

    def test_candidate_replacement_does_not_append_the_replaced_service_object(self):
        objects = ["inline-services.o", "candidate-services.o", "painter.o"]
        self.assertEqual(
            objects_to_append(objects, ["candidate-services.o"], ["inline-services.o"]),
            ["painter.o"],
        )


if __name__ == "__main__":
    unittest.main()
