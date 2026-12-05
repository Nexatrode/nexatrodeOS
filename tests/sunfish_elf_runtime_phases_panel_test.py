"""Actual entry and phase projection on both physical framebuffer fixtures."""
import os,unittest
from unittest.mock import patch
import sunfish_fast_storage_rx_work_test as parent
class Panel(unittest.TestCase):
 def test_phase_panel(self):
  with patch.dict(os.environ,SUNFISH_ELF_SERVICE_PANEL='1',SUNFISH_ELF_PHASE_PANEL='1'):
   parent.Panel('test_fast_storage_completion_work_projection').test_fast_storage_completion_work_projection()
if __name__=='__main__':unittest.main()
