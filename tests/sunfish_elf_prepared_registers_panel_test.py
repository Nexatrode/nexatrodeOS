"""Selected prepared-register profile retains independent caller/framebuffer proof."""
from pathlib import Path
import os,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_receipt_operations_panel_test as base
class Panel(unittest.TestCase):
 def test_selected_prepared_profile(self):
  run=subprocess.run
  def selected(args,*a,**kw):
   if args[0]=='rustc':
    f=next(Path(x)for x in args if str(x).endswith('/panel.rs'));f.write_text(f.read_text().replace('ELF RECEIPT OPERATIONS','ELF PREPARED REGISTERS'));args+=['--cfg','feature="sunfish-elf-prepared-registers"']
   return run(args,*a,**kw)
  changes={}
  if value:=os.getenv('SUNFISH_PREPARED_REGISTER_PANEL_CAPTURE'):changes['SUNFISH_RECEIPT_OPS_PANEL_CAPTURE']=value
  if value:=os.getenv('SUNFISH_PREPARED_REGISTER_PPM'):changes['SUNFISH_RECEIPT_OPS_PPM']=value
  with patch.dict(os.environ,changes),patch.object(base.subprocess,'run',selected):base.Panel('test_selected_receipt_operations').test_selected_receipt_operations()
if __name__=='__main__':unittest.main()
