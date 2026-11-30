from pathlib import Path
import os,json,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Costs(unittest.TestCase):
 def test_actual_snapshot_producer(self):
  source=Path(os.getenv('SUNFISH_ELF_CHECKED_COSTS_SOURCE',str(ROOT/'rust/src/qcom_elf_checked_costs.rs')))
  code='#[path='+json.dumps(str(source.resolve()))+']mod costs;\n'+r'''
#[test]fn all_six_details_and_two_domains_preserve_mapping(){let mut c=costs::ElfCheckedCosts::new(Some(std::array::from_fn(|i|100+i as u64)),Some(std::array::from_fn(|i|10+i as u32)));assert!(c.last.is_none());c.observe(Some(std::array::from_fn(|i|200+i as u64*3)),Some(std::array::from_fn(|i|20+i as u32*4)));for i in 0..8{assert_eq!(c.arm.unwrap()[i],104+i as u64);assert_eq!(c.time_delta(i),Some(108+i as u64*2));assert_eq!(c.call_delta(i),Some(10+i as u32*3));}assert_eq!(c.time_delta(8),None);assert_eq!(c.call_delta(8),None);}
#[test]fn missing_saturated_or_regressed_is_unknown_not_zero(){let mut c=costs::ElfCheckedCosts::new(Some([100;12]),Some([10;8]));c.observe(Some([99;12]),Some([9;8]));assert_eq!(c.time_delta(0),None);assert_eq!(c.call_delta(0),None);c.observe(Some([u64::MAX;12]),Some([u32::MAX;8]));assert_eq!(c.time_delta(7),None);assert_eq!(c.call_delta(7),None);c.arm=Some([u64::MAX;8]);c.arm_calls=Some([u32::MAX;8]);c.observe(Some([u64::MAX;12]),Some([u32::MAX;8]));assert_eq!(c.time_delta(0),None);assert_eq!(c.call_delta(0),None);c.observe(None,None);assert!(c.last.is_none()&&c.last_calls.is_none());assert_eq!(c.time_delta(0),None);assert_eq!(costs::ElfCheckedCosts::default().call_delta(0),None);}
'''
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'case.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test',str(p/'case.rs'),'-o',str(p/'case')],check=True);subprocess.run([str(p/'case')],check=True)
 def test_actual_native_pure_counter_getter(self):
  from sunfish_efs_close_fifo_capture_test import item
  source=Path(os.getenv('SUNFISH_ELF_COST_NATIVE_SOURCE',str(ROOT/'rust/src/sunfish_mpss_linux_transport_native.rs')))
  method=item(source.read_text(),'fn elf_io_detail_calls')
  code='struct Timing{detail_calls:[u32;6],barrier_domain_calls:[u32;2]}struct Getter{clock:Option<fn()->u64>,timing:Timing}impl Getter{'+method+'}'+r'''
#[test]fn actual_getter_copies_all_eight_counts_without_calling_clock(){let mut g=Getter{clock:Some(||panic!("CPU getter must not read clock")),timing:Timing{detail_calls:[10,11,12,13,14,15],barrier_domain_calls:[90,91]}};assert_eq!(g.elf_io_detail_calls(),Some([10,11,12,13,14,15,90,91]));g.timing.detail_calls[1]=u32::MAX;assert_eq!(g.elf_io_detail_calls().unwrap()[1],u32::MAX);g.clock=None;assert_eq!(g.elf_io_detail_calls(),None);}
'''
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'case.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test',str(p/'case.rs'),'-o',str(p/'case')],check=True);subprocess.run([str(p/'case')],check=True)
if __name__=='__main__':unittest.main()
