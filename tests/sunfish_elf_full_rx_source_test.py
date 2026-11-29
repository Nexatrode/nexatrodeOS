from pathlib import Path
import re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='e7dc5065'
from sunfish_elf_early_service_source_test import without_early
def without_full_rx(path,s):
 s=without_early(path,s)
 s=re.sub(r'/\* ELF_FULL_RX_BEGIN \*/\n.*?/\* ELF_FULL_RX_END \*/\n','',s,flags=re.S)
 if path=='rust/Cargo.toml':s=s.replace('sunfish-elf-full-rx-turn = ["sunfish-elf-wlan-boundary"]\n','')
 return s
class Boundary(unittest.TestCase):
 def test_exact_parent_outside_opt_in_turn(self):
  for f in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust/src'],text=True).splitlines()+['rust/Cargo.toml']:
   self.assertEqual(without_full_rx(f,(ROOT/f).read_text()),subprocess.check_output(['git','show',BASE+':'+f],text=True),f)
 def test_only_normal_dispatch_and_existing_retry(self):
  s=(ROOT/'rust/src/pixel_mpss_runtime_irq.rs').read_text();s=s[s.index('pub fn service_elf_full_rx_turn'):s.index('/* ELF_FULL_RX_END */',s.index('pub fn service_elf_full_rx_turn'))]
  self.assertEqual(s.count('self.dispatch(owner)'),1);self.assertIn('self.service_elf_capacity_retry(owner)',s)
  self.assertLess(s.index('self.elf_full_rx_taken=true'),s.index('self.dispatch(owner)'))
  for bad in ['while ','for ','with_io','publish_next','poll_receive','clock','elf_window','registry_reply_fifo','unsafe']:self.assertNotIn(bad,s)
  o=(ROOT/'rust/src/qcom_elf_capacity_turn.rs').read_text();o=o[o.index('/* ELF_FULL_RX_BEGIN */'):o.index('/* ELF_FULL_RX_END */')]
  o=re.sub(r'//[^\n]*','',o)
  for bad in ['trace','clock','unsafe','with_io','revalidate','first_visible']:self.assertNotIn(bad,o)
  for needed in ['self.elf_capacity_waiting','self.elf_lookup_handle','self.requests.contains','self.adapter.normal_tx_free().is_none()','self.firmware_close_is_pending()','self.pending_tftp_close.is_some()']:self.assertIn(needed,o)
 def test_runtime_one_call_precedes_other_services_and_resolves_closes(self):
  s=(ROOT/'rust/src/pixel_mpss_runtime.rs').read_text();s=s[s.index('fn service_pass('):s.index('        let server = (&mut *self.boot).server().map_err(|_| 0x51u32)?;',s.index('fn service_pass('))]
  self.assertEqual(s.count('self.router.service_elf_full_rx_turn(owner)'),1)
  for f in ['resolve_mcfg_close','resolve_firmware_close','resolve_pending_tftp_close']:self.assertIn(f,s)
if __name__=='__main__':unittest.main()
