#!/usr/bin/env python3
"""Compare upstream HTMLParser C ABI references with Rust exports and TreeHost fields."""

import argparse
import json
import re
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=root / "build/ladybird-parser-migration-review/port",
        help="Extracted upstream source root (default: isolated parser candidate)",
    )
    parser.add_argument("--strict", action="store_true", help="Exit nonzero when C++ parser exports are missing")
    args = parser.parse_args()

    cpp_path = args.source / "Libraries/LibWeb/HTML/Parser/HTMLParser.cpp"
    rust_root = args.source / "Libraries/LibWeb/HTML/Parser/Rust/src"
    cpp = cpp_path.read_text()
    rust_files = sorted(rust_root.rglob("*.rs"))
    rust = "\n".join(path.read_text() for path in rust_files)

    cpp_lifecycle = sorted(set(re.findall(r"\b(rust_html_parser_[A-Za-z0-9_]+)\s*\(", cpp)))
    rust_exports = sorted(set(re.findall(
        r"(?:#\[unsafe\(no_mangle\)\]\s*)?pub\s+(?:unsafe\s+)?extern\s+\"C\"\s+fn\s+([A-Za-z0-9_]+)", rust
    )))
    missing = sorted(set(cpp_lifecycle) - set(rust_exports))

    parser_rs = (rust_root / "parser.rs").read_text()
    tree_host_match = re.search(r"pub struct TreeHost\s*\{(.*?)\n\}", parser_rs, re.S)
    if not tree_host_match:
        raise SystemExit("Could not find Rust TreeHost declaration")
    tree_host_fields = re.findall(r"pub\s+([A-Za-z0-9_]+)\s*:", tree_host_match.group(1))
    cpp_helpers = sorted(set(re.findall(r"\bladybird_html_parser_[A-Za-z0-9_]+\s*\(", cpp)))
    cpp_helpers = [name[:-1] for name in cpp_helpers]
    helper_suffixes = {name.removeprefix("ladybird_html_parser_") for name in cpp_helpers}
    directly_named_fields = sorted(set(tree_host_fields) & helper_suffixes)
    fields_without_same_name_helper = sorted(set(tree_host_fields) - helper_suffixes)
    candidate_helper_path = Path(__file__).with_name("tree_host_missing_callbacks_candidate.cpp.inc")
    candidate_helpers = sorted(set(re.findall(
        r"\bladybird_html_parser_[A-Za-z0-9_]+\s*\(", candidate_helper_path.read_text()
    )))
    candidate_helpers = [name[:-1] for name in candidate_helpers]
    candidate_helper_suffixes = {name.removeprefix("ladybird_html_parser_") for name in candidate_helpers}
    run_result_match = re.search(r"pub enum RunResult\s*\{(.*?)\n\}", parser_rs, re.S)
    run_result_variants = re.findall(r"^\s*([A-Z][A-Za-z0-9_]+)\s*,", run_result_match.group(1), re.M) if run_result_match else []
    cpp_run_result_cases = sorted(set(re.findall(r"RustFfiHtmlParserRunResult::([A-Za-z0-9_]+)", cpp)))

    report = {
        "source": str(args.source),
        "cpp_parser_lifecycle_references": cpp_lifecycle,
        "rust_exported_c_functions": rust_exports,
        "missing_rust_lifecycle_definitions": missing,
        "tree_host_fields": tree_host_fields,
        "tree_host_field_count": len(tree_host_fields),
        "cpp_dom_helper_symbols": cpp_helpers,
        "tree_host_fields_with_directly_named_cpp_helper": directly_named_fields,
        "tree_host_fields_without_same_name_cpp_helper": fields_without_same_name_helper,
        "candidate_dom_helper_symbols_not_yet_in_upstream_cpp": candidate_helpers,
        "tree_host_fields_covered_by_candidate_helpers": sorted(set(tree_host_fields) & candidate_helper_suffixes),
        "tree_host_fields_without_any_named_helper": sorted(set(tree_host_fields) - helper_suffixes - candidate_helper_suffixes),
        "tree_builder_run_result_variants": run_result_variants,
        "cpp_run_result_cases": cpp_run_result_cases,
        "unhandled_run_result_variants": sorted(set(run_result_variants) - set(cpp_run_result_cases)),
        "note": "This source audit checks symbol presence and run-result coverage, not ABI type compatibility or runtime behavior.",
    }
    print(json.dumps(report, indent=2))
    return 1 if args.strict and missing else 0


if __name__ == "__main__":
    sys.exit(main())
