# SPDX-License-Identifier: BSD-2-Clause
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class DesktopResizeBuildOrder(unittest.TestCase):
 def test_display_mode_exists_before_dynamic_browser_is_attached(self):
  source=(ROOT/'tests/desktop_apps_utm.py').read_text()
  mode=source.index("mr('desktop_display_mode',4096,phys_addr='0x5fb92000')")
  browser=source.index('if a.browser:\n        if a.ladybird:desktop_ladybird.attach')
  self.assertLess(mode,browser)

 def test_ladybird_attach_does_not_duplicate_its_resize_mapping(self):
  source=(ROOT/'tests/desktop_apps_utm.py').read_text()
  resize=source[source.index('if a.desktop_resize:',source.index('desktop_gpu.elf')):]
  self.assertNotIn("'ladybird_web' if a.ladybird else 'native_browser'",resize)

if __name__=='__main__':unittest.main()
