# SPDX-License-Identifier: BSD-2-Clause
import unittest
from prepare import COMPLETION_SOURCE
import gated_exercise
class GatedImports(unittest.TestCase):
 def test_both_inherited_entry_points_remain_available(self):
  # Both ancestor exercises import this same module name in a full run.
  self.assertTrue(callable(getattr(gated_exercise,'exercise',None)))
  self.assertTrue(callable(getattr(gated_exercise,'completion',None)))
if __name__=='__main__':unittest.main()
