"""Scope feature selection to this child's physical-panel invocation."""
import os,unittest
from unittest.mock import patch
import sunfish_storage_gap_panel_test as parent
class Panel(unittest.TestCase):
 def test_actual_begin_panel(self):
  with patch.dict(os.environ,{'SUNFISH_STORAGE_BEGIN_PANEL':'1','SUNFISH_STORAGE_PAINT_PANEL':'1'}):parent.Panel('test_actual_gap_and_tx4_renderer').test_actual_gap_and_tx4_renderer()
if __name__=='__main__':unittest.main()
