from pathlib import Path
import json,subprocess,tempfile,unittest
from sunfish_efs_close_fifo_capture_test import item
ROOT=Path(__file__).resolve().parents[1]
class Native(unittest.TestCase):
 def test_existing_actual_getters_do_not_read_clock_or_change_counters(self):
  s=(ROOT/'rust/src/sunfish_mpss_linux_transport_native.rs').read_text();getters=item(s,'fn elf_io_totals')+item(s,'fn elf_io_calls')
  code='struct Timing{total:[u64;4],detail_total:[u64;6],barrier_domain_total:[u64;2],calls:[u32;4]}struct Getter{clock:Option<fn()->u64>,timing:Timing}impl Getter{'+getters+'}'+r'''
#[test]fn actual_copies_are_pure_and_unknown_stays_unknown(){let mut g=Getter{clock:Some(||panic!("existing pure getters must not call clock")),timing:Timing{total:[1,2,3,4],detail_total:[5,6,7,8,9,10],barrier_domain_total:[11,12],calls:[13,14,15,16]}};for _ in 0..3{assert_eq!(g.elf_io_totals(),Some([1,2,3,4,5,6,7,8,9,10,11,12]));assert_eq!(g.elf_io_calls(),Some([13,14,15,16]));}g.clock=None;assert_eq!(g.elf_io_totals(),None);assert_eq!(g.elf_io_calls(),None);}
'''
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'case.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test',str(p/'case.rs'),'-o',str(p/'case')],check=True);subprocess.run([str(p/'case')],check=True)
if __name__=='__main__':unittest.main()
