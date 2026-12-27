# SPDX-License-Identifier: BSD-2-Clause
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
from prepare import manifest_tool_from


class ManifestToolFallback(unittest.TestCase):
 def test_prefers_exact_tool_recorded_by_current_stage(self):
  with tempfile.TemporaryDirectory(prefix='native-sites-toolchain-') as temporary:
   root=Path(temporary);compiler=root/'llvm'/'23.1.7_1'/'bin'/'clang++';compiler.parent.mkdir(parents=True);compiler.write_bytes(b'recorded compiler bytes')
   digest=hashlib.sha256(compiler.read_bytes()).hexdigest();stage=root/'stage.json';base=root/'base.json'
   stage.write_text(json.dumps({'inputs':{'/opt/homebrew/opt/llvm/bin/clang++':digest}}));base.write_text(json.dumps({'inputs':{'/missing/clang++':'0'*64}}))
   self.assertEqual(manifest_tool_from((stage,base),'clang++',root),compiler)


if __name__=='__main__':unittest.main()
