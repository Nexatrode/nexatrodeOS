# SPDX-License-Identifier: BSD-2-Clause
import subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class Metrics(unittest.TestCase):
 def test_content_and_viewport_intersection(self):
  self.assertTrue((HERE/'control_metrics.h').exists(),'content clip implementation missing')
  with tempfile.TemporaryDirectory(prefix='native-control-clip-') as d:
   out=Path(d)/'test';subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(HERE/'metrics_test.cpp'),'-o',str(out)],check=True);subprocess.run([out],check=True)
if __name__=='__main__':unittest.main()
