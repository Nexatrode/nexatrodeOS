"""Actual combined renderer: writer omission/choices and independent receipt clocks.

Hardware is replaced only by the existing in-memory physical framebuffer fixture.
A missing overlay, wrong FIFO bound, dropped omission count, hidden reserve match,
or stale current IPA state must fail with an observable wrong rendered row.
"""
from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_queued_writer_panel_test as base
from sunfish_efs_close_fifo_capture_test import item
ROOT=Path(__file__).resolve().parents[1]
class WriterReceiptPanel(unittest.TestCase):
 def test_actual_writer_receipt_panel(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text()
    code=code.replace('struct ElfFifo{','struct ElfFifo{armed_at:Option<u64>,unread_at_arm:u32,remote_intent:u32,').replace('ElfFifo{fifo:', 'ElfFifo{armed_at:Some(211),unread_at_arm:104,remote_intent:0x99,fifo:')
    code=code.replace('struct ModemOwner{','struct ModemOwner{reserve_match:bool,reserve_status:[u32;4],ipa_report:Option<LinuxIpaReport>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{reserve_match:true,reserve_status:[1,1,0,9],ipa_report:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_bounded_trace_matches(&self)->bool{self.reserve_match&&self.window.is_some()}fn elf_bounded_reserve_status(&self)->[u32;4]{self.reserve_status}fn linux_ipa_report(&self)->Option<LinuxIpaReport>{self.ipa_report}')
    defs='mod ipa_model{'+item((ROOT/'rust/src/sunfish_ipa_linux_qmi.rs').read_text(),'pub struct State',True)+'}use ipa_model::State;\n#[derive(Default)]'+item((ROOT/'rust/src/sunfish_ipa_linux_qmi_owner.rs').read_text(),'pub struct LinuxIpaReport',True)
    source=Path(os.getenv('SUNFISH_ELF_WRITER_RECEIPT_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs')))
    renderer='#[path='+json.dumps(str(source))+']mod receipt_panel;\n'if source.exists()else'impl RuntimeDomain{fn show_elf_writer_receipt(&self,d:&Display,o:&ModemOwner){self.show_elf_queued_writer(d,o);}}\n'
    code=code.replace('fn main(){',defs+renderer+'fn main(){')
    # Keep literal fixture setup, replace only this test's assertions.
    code=code[:code.index(' d.rows.borrow_mut().clear();r.show_elf_queued_writer(&d,&o);')]
    code+=r'''
 o.ipa_report=Some(LinuxIpaReport{protocol:Some(State{modem_ready:true,qmi_uc_ready:true,indication_requested:true,indication_sent:true,initial_boot:false,failed:false}),protocol_complete:true,registration_requests:1,driver_requests:2,publications_committed:4,responses_accepted:3,..Default::default()});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();r.show_elf_writer_receipt(&d,o);};draw(&r,&o);
 assert_eq!(values(4),[1,1,0,9,1,1],"new view must show actual reserve status and exact match");
 assert_eq!(values(5),[111,104,0x99,1,0,119]);
 assert_eq!(values(3),[20,90,110,120]);assert_eq!(values(6),[92,107,13,12,5,1]);assert_eq!(values(7),[101,202,2,3]);assert_eq!(values(8),[29,0x1234,5,88]);assert_eq!(values(9),[10,11,12,13]);assert_eq!(values(10),[14,15,16,17]);assert_eq!(values(11),[20,21,22,23]);assert_eq!(values(12),[24,25,26,27]);assert_eq!(values(13),[28,29,30,31]);assert_eq!(values(14),[41,42,43,44,45]);
 for i in 0..8{let a=writer.records[i].unwrap();assert_eq!(values(15+i),[92+i as u32*2,93+i as u32*2,((a.command as u32)<<24)|((a.kind as u32)<<20)|((a.flags as u32)<<16)|a.transaction as u32,a.parameter,a.result as u32]);}
 assert_eq!(values(23),[1,0x6000,0,0x55,0x1234,88]);assert_eq!(values(24),[0,1,1,1,1,7]);assert_eq!(values(25),[112,115,118,0x70,119,120]);assert_eq!(values(26),[2,3,6,1,1,10]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0x1f,1,2,4,3,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_WRITER_RECEIPT_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 let saved_fifo=o.ef.take();draw(&r,&o);assert_eq!(values(26),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,10]);o.ef=saved_fifo;
 // Identical other inputs: absence differs from present unfinished before any writer.
 let saved=o.window.take().unwrap();draw(&r,&o);assert_eq!(values(4),[1,1,0,9,0,u32::MAX],"absent window must not look unfinished");assert_eq!(values(6),[u32::MAX,u32::MAX,0,0,0,0]);
 o.window=Some(Window{finished:false,writer:Writer::default(),..saved});draw(&r,&o);assert_eq!(values(4),[1,1,0,9,1,0]);assert_eq!(values(6),[u32::MAX,u32::MAX,0,0,0,0]);
 o.window.as_mut().unwrap().writer.regressed=true;draw(&r,&o);assert_eq!(values(6),[u32::MAX,u32::MAX,0,0,0,4]);
 o.window=Some(saved);
 o.reserve_match=false;o.reserve_status=[1,1,1,9];o.window.as_mut().unwrap().writer.regressed=true;draw(&r,&o);assert_eq!(values(4),[1,1,1,9,0,1]);assert_eq!(values(6),[92,107,13,12,5,5]);
 o.ipa_report.as_mut().unwrap().pending_record=true;o.ipa_report.as_mut().unwrap().record_queued=true;o.ipa_report.as_mut().unwrap().pending_message_id=Some(0x35);draw(&r,&o);assert_eq!(values(28),[0xdf,1,2,4,3,0x35]);
 o.ef.as_mut().unwrap().fifo.history_evictions=37;o.ef.as_mut().unwrap().fifo.completion.as_mut().unwrap().last_absent=None;draw(&r,&o);assert_eq!(values(5),[111,104,0x99,1,37,119]);assert_eq!(values(25),[112,u32::MAX,118,0x70,119,120]);assert_eq!(values(26),[2,u32::MAX,6,1,1,10]);
 r.hz=0;draw(&r,&o);assert_eq!(values(5),[u32::MAX,104,0x99,1,37,u32::MAX]);assert_eq!(values(7),[u32::MAX;4]);assert_eq!(values(26),[u32::MAX;6]);assert_eq!(values(15),[u32::MAX,u32::MAX,0x30,0x410,0]);
 r.hz=1000000;o.ef.as_mut().unwrap().core_done_at=Some(210);draw(&r,&o);assert_eq!(values(26),[2,u32::MAX,6,u32::MAX,10,10]);
 o.window.as_mut().unwrap().writer=Writer{active:true,regressed:true,..Writer::default()};draw(&r,&o);assert_eq!(values(6),[u32::MAX,u32::MAX,0,0,0,6]);assert_eq!(values(15),[u32::MAX;5]);
 o.window=None;o.ef=None;o.trace.elf=None;o.trace.elf_exchange=None;o.ipa_report=None;o.reserve_status=[0,0,0,9];draw(&r,&o);assert_eq!(values(4),[0,0,0,9,0,u32::MAX]);assert_eq!(values(5),[u32::MAX,u32::MAX,u32::MAX,0,u32::MAX,u32::MAX]);assert_eq!(values(6),[u32::MAX,u32::MAX,0,0,0,0]);assert_eq!(values(23),[u32::MAX;6]);assert_eq!(values(25),[u32::MAX;6]);assert_eq!(values(26),[u32::MAX;6]);assert_eq!(values(28),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 println!("Actual ELF writer-receipt panel: eight distinct records, omissions, reserve mismatch, clocks, regression, receipt bounds and live IPA passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.QueuedWriterPanel('test_actual_queued_writer_overlay').test_actual_queued_writer_overlay()
if __name__=='__main__':unittest.main()
