"""Run the complete real framebuffer fixture with the actual table-burst title branch."""
from unittest.mock import patch
import subprocess,unittest
import sunfish_registry_burst_costs_panel_test as base
class Panel(unittest.TestCase):
 def test_table_bursts_panel(self):
  original=subprocess.run
  def enabled(args,*a,**kw):
   if args[0]=='rustc':args=list(args)+['--cfg','feature="sunfish-registry-table-bursts"']
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=enabled):base.Panel('test_burst_costs').test_burst_costs()
if __name__=='__main__':unittest.main()
