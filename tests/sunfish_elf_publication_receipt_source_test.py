from pathlib import Path
import re,subprocess,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='75cbf7476c48203bd13b88ed50f3a5349115b52c'
def without_publication_receipt(s):
 s=re.sub(r'/\* ELF_PUBLICATION_RECEIPT_BEGIN \*/\n.*?/\* ELF_PUBLICATION_RECEIPT_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_PUBLICATION_RECEIPT_BEGIN\n.*?# ELF_PUBLICATION_RECEIPT_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_parent_recovery_no_transport_or_clock_changes(self):
  for name in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust'],text=True).splitlines():
   if name.endswith('.rs')or name=='rust/Cargo.toml':self.assertEqual(without_publication_receipt((ROOT/name).read_text()),subprocess.check_output(['git','show',BASE+':'+name],text=True),name)
 def test_leaf_default_off_and_read_only(self):
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-elf-publication-receipt'],['sunfish-elf-retry-work']);self.assertNotIn('sunfish-elf-publication-receipt',g.get('default',[]))
  s=(ROOT/'rust/src/pixel_mpss_elf_publication_receipt.rs').read_text()
  for forbidden in ['clock()','revalidate(','unsafe','write_volatile','read_volatile','mut ModemOwner','queue_reply(']:self.assertNotIn(forbidden,s)
if __name__=='__main__':unittest.main()
