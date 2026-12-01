from pathlib import Path
import os,json,subprocess,tempfile,unittest
from sunfish_efs_close_fifo_capture_test import item
ROOT=Path(__file__).resolve().parents[1]
class Coverage(unittest.TestCase):
 def test_actual_native_scope_and_phase_delta_fail_closed(self):
  native=Path(os.getenv('SUNFISH_ORDINARY_NATIVE_SOURCE',str(ROOT/'rust/src/sunfish_mpss_linux_transport_native.rs'))).read_text();cost_path=Path(os.getenv('SUNFISH_ORDINARY_COST_SOURCE',str(ROOT/'rust/src/qcom_reuse_cycle_costs.rs')));timing=(ROOT/'rust/src/sunfish_mpss_io_timing.rs').read_text();cost=cost_path.read_text()
  self.assertIn('self.timing.note_ordinary_io(self.clock.is_some()&&self.timing.enabled());',item(native,'fn run_profiled'))
  getter=item(native,'fn ordinary_io_epoch')if 'fn ordinary_io_epoch'in native else 'fn ordinary_io_epoch(&self)->Option<u64>{self.clock.map(|_|0)}'
  note='t.note_ordinary_io(covered);'if 'fn note_ordinary_io'in timing else 'let _=(t,covered);'
  epoch=',epoch:e'if 'pub epoch:'in cost else ''
  code='#[path='+json.dumps(str(ROOT/'rust/src/sunfish_mpss_io_timing.rs'))+']mod timing;#[path='+json.dumps(str(cost_path.resolve()))+']mod costs;use timing::IoTiming;use costs::*;struct Getter{clock:Option<fn()->u64>,timing:IoTiming}impl Getter{'+getter+'}\nfn operation(t:&mut IoTiming,covered:bool){'+note+'}\nfn snap(e:Option<u64>,n:u64)->CostSnapshot{CostSnapshot{totals:Some([n;4]),calls:Some([n as u32;4])'+epoch+'}}\n'+r'''
#[test]fn disabled_endpoints_are_unknown_and_getter_is_pure(){let mut g=Getter{clock:Some(||panic!("no new clock")),timing:IoTiming::default()};assert_eq!(g.ordinary_io_epoch(),None);g.timing.enable(true);assert_eq!(g.ordinary_io_epoch(),Some(0));assert_eq!(g.ordinary_io_epoch(),Some(0));g.clock=None;assert_eq!(g.ordinary_io_epoch(),None);}
#[test]fn disabled_io_between_enabled_endpoints_invalidates_but_scope_toggle_alone_does_not(){let mut g=Getter{clock:Some(||panic!("no new clock")),timing:IoTiming::default()};g.timing.enable(true);let before=g.ordinary_io_epoch();g.timing.enable(false);operation(&mut g.timing,false);g.timing.enable(true);let after=g.ordinary_io_epoch();let mut c=CycleCosts::default();c.record(1,snap(before,1),snap(after,1));assert_eq!(c.phase(0,0),None);let before=g.ordinary_io_epoch();g.timing.enable(false);g.timing.enable(true);let after=g.ordinary_io_epoch();c.record(2,snap(before,2),snap(after,3));assert!(c.phase(1,0).is_some());}
#[test]fn return_crossing_unprofiled_work_is_unknown_without_erasing_valid_copy_tail(){let mut c=CycleCosts::default();c.record(1,snap(Some(0),0),snap(Some(0),1));c.accept(1,snap(Some(0),2));c.consume(1,snap(Some(1),3));assert!(c.phase(0,0).is_some());assert!(c.phase(0,1).is_some());assert_eq!(c.phase(0,2),None);assert_eq!(c.aggregate(2),(None,0));let mut c=CycleCosts::default();c.record(1,snap(Some(u64::MAX),0),snap(Some(u64::MAX),1));assert_eq!(c.phase(0,0),None);}
'''
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'case.rs').write_text(code);args=['rustc','+nightly-2026-09-25','--edition=2024','--test','--cfg','feature="sunfish-ordinary-rx-return"',str(p/'case.rs'),'-o',str(p/'case')];subprocess.run(args,check=True);subprocess.run([str(p/'case')],check=True)
if __name__=='__main__':unittest.main()
