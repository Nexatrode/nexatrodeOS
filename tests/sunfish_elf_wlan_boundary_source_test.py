from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='beeee4d7b58a717104d48114d7c5efaed7e44162'
def without_boundary(path,s):
 from sunfish_elf_full_rx_source_test import without_full_rx
 s=without_full_rx(path,s)
 s=re.sub(r'/\* ELF_BOUNDARY_BEGIN \*/\n.*?/\* ELF_BOUNDARY_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-wlan-boundary = ["sunfish-startup-service-inventory"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_sources_outside_renderer(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_boundary(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_retained_metadata_only(self):
  s=(ROOT/'rust/src/pixel_mpss_elf_wlan_boundary.rs').read_text()
  for bad in ['unsafe','.publish_next(','.poll_receive(','.with_io(','.ingest(','.check(','.sample(','.restart(','clock()']:self.assertNotIn(bad,s)
  for needed in ['x.source.node','x.destination.node','x.transaction','x.wire_bytes','x.confirm_rx','e.domain_offset','e.waits_by_reason','w.first_failure','w.last_failure','w.receipts[i]','0..64']:self.assertIn(needed,s)
if __name__=='__main__':unittest.main()
