from pathlib import Path
import json,os,subprocess,tempfile,unittest
from sunfish_efs_close_fifo_capture_test import item
ROOT=Path(__file__).resolve().parents[1]
class Capture(unittest.TestCase):
 def test_actual_transmit_producer(self):
  header=item((ROOT/'rust/src/qcom_glink_fifo.rs').read_text(),'pub struct RegistryWireHeader',True)
  source=Path(os.getenv('SUNFISH_ELF_TRANSMIT_WORK_SOURCE',str(ROOT/'rust/src/qcom_elf_transmit_work.rs')))
  code=header+'\n#[path='+json.dumps(str(source.resolve()))+']mod tx;\n'+r'''
#[test]fn committed_records_retain_first_two_latest_six_and_counter_snapshots(){
 let mut w=tx::ElfTransmitWork{bytes:Some(0),..Default::default()};
 for n in 0..20{let h=RegistryWireHeader{at:Some(n as u64),tx:true,command:14,channel:2,parameter:n,bytes:8,qrtr:None,qmi:None,del_client:None,tftp:None};w.record(Some(h),8,Some([n as u64;4]),Some([n;4]));}
 assert_eq!((w.count,w.omitted,w.bytes,w.unparsed,w.unknown_samples,w.overflow),(20,12,Some(160),0,0,false));
 assert_eq!(w.records.iter().flatten().map(|r|r.ordinal).collect::<Vec<_>>(),[1,2,15,16,17,18,19,20]);let r=w.records[7].unwrap();assert_eq!((r.size,r.io,r.calls,r.header.unwrap().parameter),(8,Some([19;4]),Some([19;4]),19));
}
#[test]fn unknowns_and_overflow_are_retained(){let mut w=tx::ElfTransmitWork{bytes:Some(u64::MAX-3),count:u32::MAX,..Default::default()};w.record(None,8,None,None);assert_eq!((w.count,w.bytes,w.overflow,w.unparsed,w.unknown_samples),(u32::MAX,None,true,1,1));assert_eq!((w.records[0].unwrap().io,w.records[0].unwrap().calls),(None,None));}
'''
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'case.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test','--cfg','feature="sunfish-registry-tftp-wire"',str(p/'case.rs'),'-o',str(p/'case')],check=True);subprocess.run([str(p/'case'),'--test-threads=1'],check=True)
if __name__=='__main__':unittest.main()
