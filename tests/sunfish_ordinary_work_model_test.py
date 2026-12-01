from pathlib import Path
import os,json,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Model(unittest.TestCase):
 def test_independent_all_call_arithmetic(self):
  source=Path(os.getenv('SUNFISH_ORDINARY_WORK_MODEL_SOURCE',str(ROOT/'rust/src/qcom_ordinary_return_work.rs')))
  code='#[path='+json.dumps(str(source.resolve()))+']mod work;use work::*;'+r'''
#[test]fn independent_counts_have_no_time_or_epoch_dependency(){assert_eq!(call_delta(Some([10,20,30,40]),Some([12,23,34,45])),Some([2,3,4,5]));assert_eq!(aggregate_calls([Some([2,3,4,5]),None,Some([1,1,1,1])]),(Some([3,4,5,6]),2));}
#[test]fn missing_each_independent_regression_and_saturation_stays_unknown(){assert_eq!(call_delta(None,Some([0;4])),None);assert_eq!(call_delta(Some([0;4]),None),None);for k in 0..4{let a=[2;4];let mut b=[3;4];b[k]=1;assert_eq!(call_delta(Some(a),Some(b)),None);let mut b=[3;4];b[k]=u32::MAX;assert_eq!(call_delta(Some(a),Some(b)),None);let mut a=[2;4];a[k]=u32::MAX;assert_eq!(call_delta(Some(a),Some([u32::MAX;4])),None);}}
#[test]fn aggregate_empty_and_overflow_are_explicit(){assert_eq!(aggregate_calls([None,None]),(None,0));assert_eq!(aggregate_calls([Some([u32::MAX-1;4]),Some([1;4])]),(None,2));assert_eq!(aggregate_calls([Some([u32::MAX-2;4]),Some([3;4])]),(None,2));}
'''
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'case.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test',str(p/'case.rs'),'-o',str(p/'case')],check=True);subprocess.run([str(p/'case')],check=True)
 def test_actual_journal_gates_and_retention(self):
  code='#[path='+json.dumps(str(ROOT/'rust/src/qcom_ordinary_rx.rs'))+']mod m;use m::*;'+r'''
fn add(t:&mut OrdinaryRx,id:u32,final_data:bool)->u32{t.begin_poll();let n=t.copied(OrdinaryInput{position:8,bytes:72,data:Some((id,final_data)),..Default::default()});t.records.iter_mut().flatten().find(|r|r.ordinal==n).unwrap().work=[Some([0;4]),Some([1;4]),Some([2;4]),Some([3;4])];n}
#[test]fn exact_tail_final_return_and_id_reuse_control_count_evidence(){let mut t=OrdinaryRx::default();add(&mut t,5,true);assert_eq!(t.records[0].unwrap().all_calls(0),Some([1;4]));assert_eq!(t.records[0].unwrap().all_calls(1),None);t.tail(8,72);assert_eq!(t.records[0].unwrap().all_calls(1),Some([1;4]));assert_eq!(t.records[0].unwrap().all_calls(2),None);assert_eq!(t.returned(6,14),None);t.returned(5,14);assert_eq!(t.records[0].unwrap().all_calls(2),Some([1;4]));add(&mut t,6,false);t.tail(8,72);assert_eq!(t.returned(6,14),None);assert_eq!(t.records[1].unwrap().all_calls(2),None);add(&mut t,7,true);t.tail(8,72);add(&mut t,7,false);assert_eq!(t.records[2].unwrap().all_calls(2),None);}
#[test]fn omission_and_saturated_ordinals_do_not_bridge(){let mut t=OrdinaryRx::default();for id in 1..=20{add(&mut t,id,true);t.tail(8,72);t.returned(id,6);}assert_eq!(t.all_call_totals(2),(Some([12;4]),12));assert_eq!(t.omitted,8);assert_eq!(t.records.iter().flatten().map(|r|r.ordinal).collect::<Vec<_>>(),(1..=4).chain(13..=20).collect::<Vec<_>>());t.total=u32::MAX-1;add(&mut t,25,true);assert_eq!(t.records[11].unwrap().all_calls(0),None);t=Default::default();assert_eq!(t.all_call_totals(0),(None,0));}
'''
  with tempfile.TemporaryDirectory()as d:
   p=Path(d);(p/'case.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test','--cfg','feature="sunfish-ordinary-return-work"',str(p/'case.rs'),'-o',str(p/'case')],check=True);subprocess.run([str(p/'case')],check=True)
if __name__=='__main__':unittest.main()
