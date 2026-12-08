"""Only one existing TX4 writer loan is rescheduled; checks recover exactly."""
from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='c837ad37d7b7c18443de9f4eb7c1d5d24fa08f2c'
ACK_PATHS={'rust/Cargo.toml','rust/src/qcom_glink_qmi.rs','rust/src/qcom_tx4_credit_ack_turn.rs','rust/src/qcom_glink_fifo.rs','rust/src/pixel_mpss_elf_prerequisite_chain.rs','tests/sunfish_tx4_reuse_ack_turn_cases.rs','tests/sunfish_tx4_credit_ack_cases.rs'}
from sunfish_fast_startup_outcome_source_test import FAST_PATHS,without_fast
ACK_PATHS |= FAST_PATHS
def without_credit_ack(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=without_fast(s)
 s=re.sub(r'/\* TX4_CREDIT_ACK_BEGIN \*/\n.*?/\* TX4_CREDIT_ACK_END \*/\n','',s,flags=re.S)
 return re.sub(r'# TX4_CREDIT_ACK_BEGIN\n.*?# TX4_CREDIT_ACK_END\n','',s,flags=re.S)
class Contract(unittest.TestCase):
 def test_exact_parent_source_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_credit_ack((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,ACK_PATHS);self.assertFalse({f for f in base-current if is_rust(f)})
 def test_no_new_state_or_check_changes(self):
  for n in ['rust/src/sunfish_ipa_smem_native.rs','rust/src/sunfish_smmu_native.rs','rust/src/sunfish_mpss_linux_glink.rs','rust/src/sunfish_mpss_linux_transport_native.rs','rust/src/qcom_modem_owner.rs']:
   self.assertEqual(without_fast((ROOT/n).read_text()).encode(),subprocess.check_output(['git','show',BASE+':'+n]),n)
  s=(ROOT/'rust/src/qcom_tx4_credit_ack_turn.rs').read_text()
  for bad in ['unsafe','clock(','registry_window','first_server_check_clock','registry_publication.mask &']:self.assertNotIn(bad,s)
  self.assertLess(s.index('registry_grant_turn_used = true'),s.index('registry_publication.mask |='))
  s=(ROOT/'rust/src/qcom_glink_fifo.rs').read_text();a=s.index('/* TX4_CREDIT_ACK_BEGIN */',s.index('fn publish_first_grant_turn'));b=s.index('/* TX4_CREDIT_ACK_END */',a);scope=s[a:b]
  for required in ['granted: true','self.tftp_rx_snapshot() == Some((0, 0))','self.session.take_tx4_credit_ack_turn()','let followup = self.publish_tx4_credit_ack_guarded(generation)?']:self.assertIn(required,scope)
if __name__=='__main__':unittest.main()
