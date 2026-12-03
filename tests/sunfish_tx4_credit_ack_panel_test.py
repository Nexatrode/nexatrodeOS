"""The actual ACK-turn title retains the complete prerequisite/receipt fixture."""
from pathlib import Path
from unittest.mock import patch
import subprocess,unittest
import sunfish_elf_prerequisite_chain_panel_test as base
from sunfish_panel_compile_capture import capture_final
class Panel(unittest.TestCase):
 def test_credit_ack_panel(self):
  original=subprocess.run
  def compile_child(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));s=path.read_text();assert 't=="ELF PREREQUISITE CHAIN"'in s;s=s.replace('t=="ELF PREREQUISITE CHAIN"','t=="TX4 CREDIT ACK TURN"');path.write_text(s);args=list(args)+['--cfg','feature="sunfish-tx4-credit-ack-turn"']
   capture_final(args)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_child):base.Panel('test_prerequisite_chain').test_prerequisite_chain()
if __name__=='__main__':unittest.main()
