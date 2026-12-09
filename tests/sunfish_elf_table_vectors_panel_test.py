from pathlib import Path
import os,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_prepared_registers_panel_test as base
class Panel(unittest.TestCase):
 def test_selected_table_vector_profile(self):
  run=subprocess.run
  def selected(args,*a,**kw):
   if args[0]=='rustc':
    f=next(Path(x)for x in args if str(x).endswith('/panel.rs'));f.write_text(f.read_text().replace('ELF PREPARED REGISTERS','ELF TABLE VECTORS'));args+=['--cfg','feature="sunfish-elf-table-vectors"']
   return run(args,*a,**kw)
  changes={}
  if value:=os.getenv('SUNFISH_TABLE_VECTOR_PANEL_CAPTURE'):changes['SUNFISH_PREPARED_REGISTER_PANEL_CAPTURE']=value
  if value:=os.getenv('SUNFISH_TABLE_VECTOR_PPM'):changes['SUNFISH_PREPARED_REGISTER_PPM']=value
  with patch.dict(os.environ,changes),patch.object(base.subprocess,'run',selected):base.Panel('test_selected_prepared_profile').test_selected_prepared_profile()
if __name__=='__main__':unittest.main()
