"""Actual producer and physical renderer: ledger plus bounded decoded RX journal."""
from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_admission_receipts_panel_test as base
from sunfish_efs_close_fifo_capture_test import item
ROOT=Path(__file__).resolve().parents[1]
class RxPanel(unittest.TestCase):
 def test_actual_admission_rx_panel(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    args=list(args);args[2:2]=['--cfg','feature="sunfish-registry-tftp-wire"']
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();code=code[:code.index(' let draw=')]
    code=code.replace('[11,12,13,14,16,17,21,25].contains(&n)','n<29')
    code=code.replace('struct ElfFifo{','struct ElfFifo{armed_at:Option<u64>,unread_at_arm:u32,remote_intent:u32,').replace('ElfFifo{fifo:', 'ElfFifo{armed_at:Some(211),unread_at_arm:104,remote_intent:0x99,fifo:')
    code=code.replace('struct ModemOwner{','struct ModemOwner{rx_work:Option<rx_producer::ElfReceiveWork>,reserve_match:bool,ipa_report:Option<LinuxIpaReport>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{rx_work:None,reserve_match:true,ipa_report:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_receive_work(&self)->Option<&rx_producer::ElfReceiveWork>{self.rx_work.as_ref()}fn elf_bounded_reserve_status(&self)->[u32;4]{[1,1,1,9]}fn elf_bounded_trace_matches(&self)->bool{self.reserve_match&&self.window.is_some()}fn linux_ipa_report(&self)->Option<LinuxIpaReport>{self.ipa_report}')
    code=code.replace('struct Turns{','struct Turns{max_gap:u64,max_call:u64,').replace('let turns=Turns{','let turns=Turns{max_gap:33,max_call:44,')
    defs=item((ROOT/'rust/src/qcom_glink_fifo.rs').read_text(),'pub struct RegistryWireHeader',True)+'\n#[path='+json.dumps(str(ROOT/'rust/src/qcom_elf_receive_work.rs'))+']mod rx_producer;\n'
    defs+='mod ipa_model{'+item((ROOT/'rust/src/sunfish_ipa_linux_qmi.rs').read_text(),'pub struct State',True)+'}use ipa_model::State;\n#[derive(Default)]'+item((ROOT/'rust/src/sunfish_ipa_linux_qmi_owner.rs').read_text(),'pub struct LinuxIpaReport',True)
    source=Path(os.getenv('SUNFISH_ELF_ADMISSION_RX_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_admission_rx.rs')))
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod rx_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_admission_rx(&self,d:&Display,o:&ModemOwner){self.show_elf_admission_receipts(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 let mut work=rx_producer::ElfReceiveWork{arm_io:Some([1000,2000,3000,4000]),..Default::default()};
 for n in 0..24{let h=RegistryWireHeader{at:Some(300+n),tx:false,command:if n==23{14}else{6},channel:2,parameter:0x20+n as u32,bytes:8,qrtr:Some([1,0x49+n as u32,0x5000]),qmi:Some((2,n as u16,0x21)),del_client:None,tftp:Some([0x50001,19])};work.record(Some(h),8,Some([1000+n*10,2000+n*20,3000+n*30,4000+n*40]),n==23);}
 o.rx_work=Some(work);o.ipa_report=Some(LinuxIpaReport{protocol:Some(State{modem_ready:true,qmi_uc_ready:true,indication_requested:true,indication_sent:true,initial_boot:false,failed:false}),protocol_complete:true,registration_requests:1,driver_requests:1,publications_committed:4,responses_accepted:1,..Default::default()});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_admission_rx(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert!(d.rows.borrow().iter().any(|(n,second,_)|*n==12&&*second),"new view must render decoded journal metadata");assert_eq!(values(12),[24,0,0,0,0,1],"new view must retain decoded journal state");assert_eq!(values(2),[0,13,5,3,0,31]);assert_eq!(values(3),[20,90,110,120,70,20]);assert_eq!(values(4),[30,35,40,60,70,90]);assert_eq!(values(5),[1,1,1,9,1,1]);assert_eq!(values(6),[111,104,0x99,1,0,119]);assert_eq!(values(7),[112,115,118,0x70,119,120]);assert_eq!(values(8),[1,0,0x41101,0,0,0]);
 for i in 0..8{assert_eq!(wire(10+i/4,i%4),[60+i as u32*3,2+i as u32*2,if i==7{0}else{1+i as u32%4},2,0x1900+i as u32,((0x10+i as u32)<<16)|((0x30+i as u32)<<8)|4,0xf0000000+i as u32,((0x40+i as u32)<<16)|((0x70+i as u32)<<8)|7,0xe0000000+i as u32]);}
 for i in 0..24{let n=13+i/2;let lane=i%2*2;assert_eq!(wire(n,lane),[i as u32+1,200+i as u32,0x20000|if i==23{14}else{6},0x20+i as u32,8,(i as u32+1)*8,0,2]);assert_eq!(wire(n,lane+1),[i as u32*10,i as u32*20,i as u32*30,i as u32*40,1,0x49+i as u32,0x5000,((i as u32)<<16)|0x21,0x50001]);}
 assert_eq!(values(25),[192,0,200,223,1,1]);assert_eq!(values(26),[230,460,690,920,33,44]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0x1f,1,1,4,1,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_ADMISSION_RX_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 // Producer-built eviction: a real ordinal gap must reach the physical rows.
 let saved=o.rx_work.take();let mut evicted=rx_producer::ElfReceiveWork::default();for n in 0..40{let h=RegistryWireHeader{at:Some(400+n),tx:false,command:13,channel:0,parameter:0,bytes:8,qrtr:None,qmi:None,del_client:None,tftp:None};evicted.record(Some(h),8,None,n==39);}o.rx_work=Some(evicted);draw(&r,&o);assert_eq!(values(12),[40,16,0,0,0,1]);assert_eq!(wire(15,0)[0],21);assert_eq!(wire(24,2)[0],40);assert_eq!(values(25)[..2],[320,0]);
 let mut overflow=rx_producer::ElfReceiveWork::default();overflow.bytes=Some(u64::MAX-3);overflow.record(None,8,None,false);o.rx_work=Some(overflow);draw(&r,&o);assert_eq!(values(12),[1,0,1,1,1,0]);assert_eq!(&wire(13,0)[5..7],&[u32::MAX,u32::MAX]);assert_eq!(&values(25)[..2],&[u32::MAX,u32::MAX]);o.rx_work=saved;
 o.reserve_match=false;o.rx_work.as_mut().unwrap().overflow=true;o.rx_work.as_mut().unwrap().omitted=9;draw(&r,&o);assert_eq!(values(5),[1,1,1,9,0,1]);assert_eq!(values(12),[24,9,0,0,1,1]);
 o.rx_work.as_mut().unwrap().records[23].as_mut().unwrap().io=Some([1,2460,u64::MAX,4920]);draw(&r,&o);assert_eq!(values(26),[u32::MAX,460,u32::MAX,920,33,44]);
 r.hz=0;draw(&r,&o);assert_eq!(values(3),[u32::MAX;6]);assert_eq!(wire(13,0)[1],u32::MAX);assert_eq!(wire(13,0)[5],8);assert_eq!(values(26),[u32::MAX;6]);r.hz=1000000;
 o.rx_work=None;o.window=None;o.ef=None;o.ipa_report=None;draw(&r,&o);assert_eq!(values(5),[1,1,1,9,0,u32::MAX]);assert_eq!(values(12),[0,0,0,0,0,0]);assert_eq!(wire(13,0),[u32::MAX;8]);assert_eq!(wire(13,1),[u32::MAX;9]);assert_eq!(values(6),[u32::MAX,u32::MAX,u32::MAX,0,u32::MAX,u32::MAX]);assert_eq!(values(28),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual admission/RX view: all ledger attempts,24decoded records, byte ends, sample-start clocks, IO regression, omissions, unknowns and live state passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.AdmissionReceiptsPanel('test_actual_admission_receipts').test_actual_admission_receipts()
if __name__=='__main__':unittest.main()
