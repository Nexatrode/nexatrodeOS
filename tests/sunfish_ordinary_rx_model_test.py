from pathlib import Path
import os,json,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Model(unittest.TestCase):
 def test_actual_ordinary_metadata(self):
  source=Path(os.getenv('SUNFISH_ORDINARY_RX_MODEL_SOURCE',str(ROOT/'rust/src/qcom_ordinary_rx.rs')))
  code='#[path='+json.dumps(str(source.resolve()))+']mod m;use m::*;\n'+r'''
fn input(id:u32,final_data:bool)->OrdinaryInput{OrdinaryInput{position:8,bytes:72,head:Some([0x80010009,id,72,4,u32::MAX,u32::MAX,u32::MAX]),data:Some((id,final_data))}}
#[test]fn exact_copy_tail_return_without_overlap(){let mut t=OrdinaryRx::default();t.begin_poll();let n=t.copied(input(0x44,true));assert_eq!(n,1);assert_eq!(t.tail(8,72),Some(1));assert_eq!(t.returned(0x44,14),Some(1));let r=t.records[0].unwrap();assert_eq!(r.flags&14,14);assert_eq!(r.return_command,Some(14));assert_eq!(t.returned(0x44,14),None);assert_eq!((t.tail_total,t.return_total,t.unmatched_return),(1,1,1));}
#[test]fn partial_fragment_wrong_tail_and_unreturned_reuse_never_rebind(){let mut t=OrdinaryRx::default();t.begin_poll();t.copied(input(5,false));assert_eq!(t.tail(8,72),Some(1));assert_eq!(t.returned(5,6),None);t.begin_poll();t.copied(input(6,true));assert_eq!(t.tail(16,72),None);assert_eq!(t.returned(6,6),None);t.begin_poll();t.copied(input(7,true));t.tail(8,72);t.begin_poll();t.copied(input(7,false));assert!(t.records[2].unwrap().flags&16!=0);assert_eq!(t.returned(7,14),None);t.tail(8,72);assert_eq!(t.returned(7,14),None);assert_eq!(t.returned(7,8),None);}
#[test]fn poll_tokens_early_paths_retention_and_saturation_are_explicit(){let mut t=OrdinaryRx::default();for i in 1..=20{t.begin_poll();t.copied(input(i,true));t.tail(8,72);t.returned(i,6);}assert_eq!((t.polls,t.total,t.omitted),(20,20,8));assert_eq!(t.records.iter().flatten().map(|r|r.ordinal).collect::<Vec<_>>(),(1..=4).chain(13..=20).collect::<Vec<_>>());t.begin_poll();assert_eq!(t.tail(8,72),None);t.total=u32::MAX-1;t.copied(input(21,true));assert_eq!(t.tail(8,72),None);assert_eq!(t.returned(21,6),None);assert_eq!(t.total,u32::MAX);t=Default::default();assert_eq!(t,OrdinaryRx::default());}
'''
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'case.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test',str(p/'case.rs'),'-o',str(p/'case')],check=True);subprocess.run([str(p/'case')],check=True)
if __name__=='__main__':unittest.main()
