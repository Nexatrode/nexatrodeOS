# SPDX-License-Identifier: BSD-2-Clause
import subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class Prefix(unittest.TestCase):
 def test_shaping_prefix_never_splits_a_surrogate_pair(self):
  self.assertTrue((HERE/'selection_prefix.h').exists(),'surrogate-safe shape prefix missing')
  with tempfile.TemporaryDirectory(prefix='native-selection-prefix-') as d:
   binary=Path(d)/'test';subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(HERE/'prefix_test.cpp'),'-o',str(binary)],check=True);subprocess.run([binary],check=True)
if __name__=='__main__':unittest.main()
