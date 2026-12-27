#!/usr/bin/env python3
"""Prepare the native SRI source with safe parsing of empty hash components."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/SRI/SRI.cpp'


def write_patched(destination: Path) -> None:
    source = UPSTREAM.read_text()
    replacements = (
        ("        auto hash_with_opt_token_list = item.split_view('?');",
         "        auto hash_with_opt_token_list = item.split_view('?', SplitBehavior::KeepEmpty);\n"
         "        if (hash_with_opt_token_list.is_empty())\n"
         "            return {};"),
        ("        auto hash_expr_token_list = hash_expression.split_view('-');",
         "        auto hash_expr_token_list = hash_expression.split_view('-', SplitBehavior::KeepEmpty);\n"
         "        if (hash_expr_token_list.is_empty())\n"
         "            return {};"),
    )
    for before, after in replacements:
        assert source.count(before) == 1, 'unexpected upstream SRI parser revision'
        source = source.replace(before, after)
    destination.write_text(source)
