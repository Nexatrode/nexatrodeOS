# SPDX-License-Identifier: BSD-2-Clause
from pathlib import Path
import subprocess,sys,unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
BASELINE='--baseline' in sys.argv
if BASELINE:sys.argv.remove('--baseline')
class History(unittest.TestCase):
 def test_tagged_history(self):
  stage=ROOT/'build/ladybird-native-fragments';stage.mkdir(exist_ok=True)
  include=ROOT/'experiments/ladybird-native-history' if BASELINE else HERE
  source=stage/'history-test-source.cpp';source.write_text((HERE/'history_test.cpp').read_text().replace('#include \"history.h\"','#include <history.h>'))
  command=['clang++','-std=c++20','-Wall','-Wextra','-Werror','-I',str(include),str(source),'-o',str(stage/'history-test')]
  subprocess.run(command,check=True);subprocess.run([str(stage/'history-test')],check=True)
if __name__=='__main__':unittest.main()
