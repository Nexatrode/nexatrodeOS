# SPDX-License-Identifier: BSD-2-Clause
import re,unittest
from frame_sync import frame_pattern
class Frames(unittest.TestCase):
 def frame(self,value,end='\n'):return 'PAINT|FRAME|phase=100|revision=368|hash=42|width=696|scroll='+value+end
 def test_partial_prefix_is_not_a_frame(self):
  self.assertIsNone(re.search(frame_pattern(),'PAINT|FRAME|phase=100|revision='))
 def test_partial_scroll_digits_are_not_a_frame(self):
  self.assertIsNone(re.search(frame_pattern(),self.frame('22','')))
 def test_matching_complete_frame(self):
  self.assertEqual(re.search(frame_pattern(220),self.frame('220'))['scroll'],'220')
 def test_old_frame_after_scroll_is_not_matching(self):
  self.assertIsNone(re.search(frame_pattern(220),self.frame('0')))
 def test_partial_then_complete_stream(self):
  text=self.frame('0')+'BROWSER|SCROLL|y=220\n'+self.frame('22','');start=text.index('BROWSER|SCROLL');
  self.assertIsNone(re.search(frame_pattern(220),text[start:]));text+='0\n';self.assertEqual(re.search(frame_pattern(220),text[start:])['scroll'],'220')
if __name__=='__main__':unittest.main()
