from pathlib import Path
import json,os,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Trace(unittest.TestCase):
 def test_actual_bounded_producer(self):
  source=Path(os.getenv('SUNFISH_ELF_DENIED_TRACE_SOURCE',str(ROOT/'rust/src/qcom_elf_denied_trace.rs')))
  code='#[path='+json.dumps(str(source.resolve()))+']mod capture;\n'+r'''
#[test]fn trace_retains_first_four_latest_eight_with_explicit_omissions(){let mut t=capture::ElfDeniedTrace::default();for n in 0..20{t.record(capture::ElfDeniedReturn{pass:n+1,intent:n,promotion:n%3,..Default::default()});}assert_eq!((t.count,t.omitted),(20,8));assert_eq!(t.records.iter().flatten().map(|r|r.pass).collect::<Vec<_>>(),(1..=4).chain(13..=20).collect::<Vec<_>>());assert_eq!(t.promotions,[7,7,6]);t.revoke(capture::ElfDeniedRevoke{intent:0x46,command:9,chunk:8,remaining:44,after_pass:3});assert_eq!(t.revokes,1);assert_eq!(t.last_revoke.unwrap().remaining,44);}
#[test]fn counters_never_wrap_and_optional_return_state_stays_unknown(){let mut t=capture::ElfDeniedTrace{count:u32::MAX,revokes:u32::MAX,..Default::default()};t.record(capture::ElfDeniedReturn::default());t.revoke(capture::ElfDeniedRevoke::default());assert_eq!((t.count,t.revokes),(u32::MAX,u32::MAX));assert!(t.overflow);assert_eq!(t.records[0].unwrap().state_returned,None);assert_eq!(t.records[0].unwrap().requested,None);}
'''
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'case.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test',str(p/'case.rs'),'-o',str(p/'case')],check=True);subprocess.run([str(p/'case')],check=True)
if __name__=='__main__':unittest.main()
