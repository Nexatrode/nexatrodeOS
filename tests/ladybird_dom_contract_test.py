#!/usr/bin/env python3
"""Apply the diskless authority regression checks to the DOM migration fixture."""
import unittest
from pathlib import Path
import ladybird_web_contract_test as parser

ROOT = Path(__file__).resolve().parents[1]

class DOMContract(unittest.TestCase):
    def test_actual_dom_migration_profile(self):
        parser.contract.validate((ROOT / 'build/ladybird-native-dom/probe.system').read_text())

    # Keep the same negative authority/memory mutations as the prerequisite;
    # the native DOM experiment must not silently acquire device or disk access.
    test_rejects_extra_authority_or_memory = parser.Contract.test_rejects_extra_authority_or_memory

if __name__ == '__main__':
    unittest.main()
