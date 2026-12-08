"""New selected title with the inherited independent full-frame phase oracle."""
from pathlib import Path
import os, subprocess, unittest
from unittest.mock import patch
import sunfish_elf_validation_phases_panel_test as base

class Panel(unittest.TestCase):
 def test_selected_zero_table_groups(self):
  run=subprocess.run
  def selected(args,*a,**kw):
   if args[0]=='rustc':
    source=next(Path(x)for x in args if str(x).endswith('/panel.rs'))
    source.write_text(source.read_text().replace('ELF VALIDATION PHASES','ELF ZERO TABLE GROUPS'))
    args+=['--cfg','feature="sunfish-elf-zero-table-groups"']
   return run(args,*a,**kw)
  with patch.object(base.subprocess,'run',selected):
   base.Panel('test_selected_elf_validation_phases').test_selected_elf_validation_phases()

if __name__=='__main__':unittest.main()
