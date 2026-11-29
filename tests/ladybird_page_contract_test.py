#!/usr/bin/env python3
"""Verify that the native headless port has no extra device or storage authority."""
import unittest
from pathlib import Path
import ladybird_web_contract_test as parser
ROOT=Path(__file__).resolve().parents[1]
class PageContract(unittest.TestCase):
    def test_actual_page_profile(self):parser.contract.validate((ROOT/'build/ladybird-native-page/probe.system').read_text())
    test_rejects_extra_authority_or_memory=parser.Contract.test_rejects_extra_authority_or_memory
if __name__=='__main__':unittest.main()
