"""Reconstruct the previous complete Rust tree; whitelist pure view getters."""
from pathlib import Path
import io, re, subprocess, tarfile, unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='23e4059d'

def without_sched(path, s):
 from sunfish_elf_between_source_test import without_between
 s=without_between(path,s)
 s=re.sub(r'/\* ELF_SCHED_RX_BEGIN \*/\n.*?/\* ELF_SCHED_RX_END \*/\n', '', s, flags=re.S)
 return re.sub(r'# ELF_SCHED_RX_BEGIN\n.*?# ELF_SCHED_RX_END\n', '', s, flags=re.S)

class Boundary(unittest.TestCase):
 def test_exact_parent_sources_and_pure_view(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests']))) as archive:
   for entry in archive.getmembers():
    if not entry.isfile() or (entry.name.startswith('tests/') and not entry.name.endswith('.rs')): continue
    self.assertEqual(without_sched(entry.name,(ROOT/entry.name).read_text()),archive.extractfile(entry).read().decode(),entry.name)
  source=(ROOT/'rust/src/pixel_mpss_elf_scheduling_rx.rs').read_text()
  self.assertEqual(set(re.findall(r'owner\.(\w+)\(',source)),{'service_registry_trace','elf_window_trace','elf_reply_fifo','elf_receive_work','elf_transmit_work','elf_bounded_reserve_status','elf_bounded_trace_matches','elf_queued_turn_trace','tftp_wire_counts','remote_server','linux_ipa_report'})
  self.assertNotRegex(source,r'\b(unsafe|volatile|now|clock|publish|poll_receive|notify)\s*\(')
  self.assertNotIn('alloc::',source)
  route=(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs').read_text()
  self.assertLess(route.index('self.show_elf_scheduling_rx(d,owner)'),route.index('self.show_return_callers(d,owner)'))

if __name__=='__main__':unittest.main()
