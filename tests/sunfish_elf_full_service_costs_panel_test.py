"""Full selected receipt/cost projection with the new native diagnostic feature."""
import os,unittest
from unittest.mock import patch
import sunfish_elf_receipt_cost_ledger_panel_test as parent
class Panel(unittest.TestCase):
 def test_selected_full_service_costs(self):
  with patch.dict(os.environ,{'SUNFISH_RECEIPT_LEDGER_EXTRA_FEATURE':'sunfish-elf-full-service-costs','SUNFISH_RECEIPT_LEDGER_TITLE':'ELF FULL SERVICE COSTS'}):
   parent.Panel('test_selected_receipt_ledger').test_selected_receipt_ledger()
if __name__=='__main__':unittest.main()
