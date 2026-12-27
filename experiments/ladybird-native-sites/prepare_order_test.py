# SPDX-License-Identifier: BSD-2-Clause
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent

class PrepareOrder(unittest.TestCase):
 def test_binding_profile_is_staged_before_inline_style_generation(self):
  source=(HERE/'prepare.py').read_text()
  self.assertLess(source.index("for name in ('input_handoff.h','stb_image.h','binding-profile.json')"),source.index('prepare_inline_style_profile()'))

if __name__=='__main__':unittest.main()
