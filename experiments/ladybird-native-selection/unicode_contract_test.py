# SPDX-License-Identifier: BSD-2-Clause
"""Type-check the real freestanding bridge without writing compiler depfiles."""
import json,subprocess,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
class Contract(unittest.TestCase):
 def test_native_utf16_boundary_client_compiles(self):
  self.assertTrue((HERE/'editing_unicode.h').exists(),'native Unicode boundary client missing')
  old=json.loads((ROOT/'build/ladybird-native-selection/HTMLInputElement.command.json').read_text());options=old[1:old.index('-c')];flags=[];i=0
  while i<len(options):
   flag=options[i];i+=1
   if flag in ('-MF','-MT','-MQ'):i+=1;continue
   if flag in ('-MD','-MMD','-MP'):continue
   flags.append(flag)
  result=subprocess.run([old[0],*flags,'-fsyntax-only',str(HERE/'unicode_contract.cpp')],capture_output=True,text=True)
  self.assertEqual(result.returncode,0,result.stderr[-4000:])
if __name__=='__main__':unittest.main()
