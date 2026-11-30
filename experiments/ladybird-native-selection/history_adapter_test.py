# SPDX-License-Identifier: BSD-2-Clause
"""Keep the inherited full history/focus tests except the explicit scroll0 input."""
import unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class Adapter(unittest.TestCase):
 def test_no_other_predecessor_checks_are_modified(self):
  original=(HERE.parent/'ladybird-native-inline-style/history_exercise.py').read_text();marker="  wanted=step('home')";self.assertEqual(original.count(marker),1)
  replacement="  if n:\n   wanted=step('home')\n  else:\n   wanted=-1\n   for _ in range(16):\n    wanted=step('pgup')\n    if wanted==0:break\n   assert wanted==0,'bounded PageUp did not reach page start'"
  self.assertEqual((HERE/'history_exercise.py').read_text(),original.replace(marker,replacement))
 def test_owned_runtime_exercises_the_owned_adapter(self):
  import exercise
  self.assertEqual(Path(exercise.parent.parent.parent.history.__file__).resolve(),HERE/'history_exercise.py')
if __name__=='__main__':unittest.main()
