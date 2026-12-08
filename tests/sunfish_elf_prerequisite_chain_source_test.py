"""Display-only leaf: exact recovery of every parent runtime/check source."""
from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
from sunfish_tx4_credit_ack_source_test import ACK_PATHS, without_credit_ack
BASE='ca312ed6f0206decf7f05cb8bd736323c8d8c5c1'
CHAIN_PATHS={'rust/Cargo.toml','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/pixel_mpss_elf_prerequisite_chain.rs'} | ACK_PATHS
def without_chain(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=without_credit_ack(s)
 s=re.sub(r'/\* ELF_CHAIN_BEGIN \*/\n.*?/\* ELF_CHAIN_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_CHAIN_BEGIN\n.*?# ELF_CHAIN_END\n','',s,flags=re.S)
class Contract(unittest.TestCase):
 def test_exact_parent_runtime_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_chain((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_runtime_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,CHAIN_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
 def test_read_only_and_exact_scope(self):
  s=(ROOT/'rust/src/pixel_mpss_elf_prerequisite_chain.rs').read_text()
  for bad in ['unsafe','.sample(','.observe(','.read_rx(','.publish_next(','.queue_','clock()']:self.assertNotIn(bad,s)
  for required in ['p.older_transaction==3','p.newer_transaction==4','p.peer.node==0','p.peer.port==9','v.transaction==4','r.diagnostic_reservation()==f.reservation','for i in 0..8','for i in 0..4']:self.assertIn(required,s)
  s=(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs').read_text();self.assertLess(s.index('{self.show_elf_prerequisite_chain'),s.index('{self.show_registry_validation_phases'))
if __name__=='__main__':unittest.main()
