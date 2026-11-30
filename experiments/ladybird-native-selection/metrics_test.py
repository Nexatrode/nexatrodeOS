# SPDX-License-Identifier: BSD-2-Clause
import subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class Metrics(unittest.TestCase):
 def test_native_ranges_windows_clusters_and_scroll_under_sanitizers(self):
  self.assertTrue((HERE/'selection_metrics.h').exists(),'native caret/range geometry missing')
  with tempfile.TemporaryDirectory(prefix='native-selection-metrics-') as directory:
   binary=Path(directory)/'test';subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(HERE/'selection_metrics_test.cpp'),'-o',str(binary)],check=True)
   process=subprocess.run([str(binary)],capture_output=True,text=True);self.assertEqual(process.returncode,0,process.stderr)
if __name__=='__main__':unittest.main()
