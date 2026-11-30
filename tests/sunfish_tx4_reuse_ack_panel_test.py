import subprocess,unittest
from unittest.mock import patch
import sunfish_tx4_publication_chain_panel_test as base
class Panel(unittest.TestCase):
 def test_actual_reuse_ack_panel(self):
  original=subprocess.run
  def compile_leaf(args,*a,**kw):
   if args[0]=='rustc':args=[*args,'--cfg','feature="sunfish-tx4-reuse-ack-turn"']
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_leaf):base.Panel('test_actual_tx4_publication_chain').test_actual_tx4_publication_chain()
if __name__=='__main__':unittest.main()
