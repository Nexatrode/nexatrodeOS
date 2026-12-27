# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('desktop_maps',ROOT/'experiments/desktop-apps/maps.py')
maps=importlib.util.module_from_spec(spec);spec.loader.exec_module(maps)

class LadybirdMapsValidation(unittest.TestCase):
 def test_ladybird_frontend_is_checked_for_map_memory_isolation(self):
  domains={name:ET.Element('protection_domain',name=name) for name in ('chat_ui','wallet_ui','ladybird_web','wallet_app','simplex_agent','vault')}
  maps.validate_app_memory_isolation(domains)
  ET.SubElement(domains['ladybird_web'],'map',mr='map_heap')
  with self.assertRaises(AssertionError):maps.validate_app_memory_isolation(domains)

 def test_netsurf_frontend_remains_supported(self):
  domains={name:ET.Element('protection_domain',name=name) for name in ('chat_ui','wallet_ui','native_browser','wallet_app','simplex_agent','vault')}
  maps.validate_app_memory_isolation(domains)

if __name__=='__main__':unittest.main()
