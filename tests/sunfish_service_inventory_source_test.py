from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='9688df35'
def without_service_inventory(path,s):
 from sunfish_elf_full_rx_source_test import without_full_rx
 s=without_full_rx(path,s)
 s=re.sub(r'/\* ELF_BOUNDARY_BEGIN \*/\n.*?/\* ELF_BOUNDARY_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-wlan-boundary = ["sunfish-startup-service-inventory"]\n','')
 s=re.sub(r'/\* SERVICE_INVENTORY_BEGIN \*/\n.*?/\* SERVICE_INVENTORY_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-startup-service-inventory = ["sunfish-ruleset-queued-rx"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_production_sources_outside_display(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_service_inventory(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_only_retained_metadata_is_read(self):
  s=(ROOT/'rust/src/pixel_mpss_service_inventory.rs').read_text()
  for bad in ['unsafe','.publish_next(','.poll_receive(','.with_io(','.ingest(','.check(','.sample(','.remote_server_prepared(','.restart(','clock()']:self.assertNotIn(bad,s)
  self.assertIn('for i in 0..64',s);self.assertIn('MAX_SERVERS==64',s)
if __name__=='__main__':unittest.main()
