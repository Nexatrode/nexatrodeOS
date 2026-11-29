from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='22786a58'
from sunfish_tx4_prearm_ops_source_test import without_prearm_ops
def without_tx4_window(path,s):
 s=without_prearm_ops(path,s)
 s=re.sub(r'/\* TX4_PUBLICATION_WINDOW_BEGIN \*/\n.*?/\* TX4_PUBLICATION_WINDOW_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-tx4-publication-window = ["sunfish-elf-admission-ledger"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_outside_display_dispatch(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_tx4_window(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_new_panel_is_read_only_and_does_not_chain_old_renderers(self):
  s=(ROOT/'rust/src/pixel_mpss_tx4_publication_window.rs').read_text()
  for bad in ['&mut self','&mut ModemOwner','.poll(','.service_registry_step(','.service_tftp_', '.set_', '.offer_', '.notified(','.ingest(','.read_rx_at(','.publish_next(','.revalidate(','.write_tx(','.observe(', 'unsafe', 'clock()', 'self.show_']:self.assertNotIn(bad,s)
  self.assertIn('for n in 2..=28',s);self.assertIn('p.older_transaction==3&&p.newer_transaction==4',s);self.assertIn('p.transaction==4',s)
if __name__=='__main__':unittest.main()
