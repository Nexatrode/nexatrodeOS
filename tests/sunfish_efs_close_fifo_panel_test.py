"""Real physical renderer: exact EFS close/receipt joins and live IPA state."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_elf_admission_receipts_panel_test as base
from sunfish_efs_close_fifo_capture_test import item
ROOT=Path(__file__).resolve().parents[1]
class ClosePanel(unittest.TestCase):
 def test_actual_close_panel(self):
  tree=ast.parse((ROOT/'tests/sunfish_elf_admission_receipts_panel_test.py').read_text());m=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_admission_receipts');prefix=[]
  for n in m.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'receipt-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index(' let draw=')]
  code=code.replace('struct Fifo{peer_tail_at:','struct Fifo{close:Option<RxDone>,peer_tail_at:').replace('Fifo{peer_tail_at:','Fifo{close:None,peer_tail_at:')
  code=code.replace('struct ModemOwner{','struct ModemOwner{ipa_report:Option<LinuxIpaReport>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{ipa_report:None,').replace('impl ModemOwner{','impl ModemOwner{fn linux_ipa_report(&self)->Option<LinuxIpaReport>{self.ipa_report}')
  code=code.replace('[11,12,13,14,16,17,21,25]','[22,23,24,25]')
  defs='mod ipa_model{'+item((ROOT/'rust/src/sunfish_ipa_linux_qmi.rs').read_text(),'pub struct State',True)+'}use ipa_model::State;\n#[derive(Default)]'+item((ROOT/'rust/src/sunfish_ipa_linux_qmi_owner.rs').read_text(),'pub struct LinuxIpaReport',True)+'impl Fifo{fn efs_close_visibility(&self)->Option<RxDone>{self.close}}\n'
  source=Path(os.getenv('SUNFISH_EFS_CLOSE_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_efs_close_fifo.rs')))
  renderer='#[path='+json.dumps(str(source))+']mod close_panel;\n'if source.exists()else'impl RuntimeDomain{fn show_efs_close_fifo(&self,_d:&Display,_o:&ModemOwner){}}\n'
  code=code.replace('fn main(){',defs+renderer+'fn main(){')
  code+=r'''
 o.ipa_report=Some(LinuxIpaReport{protocol:Some(State{modem_ready:true,qmi_uc_ready:true,indication_requested:true,indication_sent:true,initial_boot:false,failed:false}),protocol_complete:true,registration_requests:1,driver_requests:1,publications_committed:4,responses_accepted:1,..Default::default()});
 o.trace.elf_exchange.as_mut().unwrap().confirm_rx=1;o.trace.elf_exchange.as_mut().unwrap().qmi_matches_reference=true;o.trace.elf_exchange.as_mut().unwrap().host_credit=Some(Credit{remote_intent:Some(0),requested:true,completed:true,before_reply:Some([true,false])});
 o.efs[0].as_mut().unwrap().unread_at_arm=88;o.efs[0].as_mut().unwrap().unread_at_close=Some(72);o.efs[0].as_mut().unwrap().fifo.close=Some(RxDone{last_absent:None,first_visible:Some(123),bytes_ahead:Some(16),visible_at_close:None});
 o.efs[1].as_mut().unwrap().unread_at_arm=0;o.efs[1].as_mut().unwrap().unread_at_close=Some(80);o.efs[1].as_mut().unwrap().fifo.close=Some(RxDone{last_absent:Some(190),first_visible:Some(200),bytes_ahead:Some(24),visible_at_close:None});o.efs[1].as_mut().unwrap().fifo.completion.as_mut().unwrap().visible_at_close=Some(false);
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_efs_close_fifo(&d,o);};let wire=|n:usize,lane:usize|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert!(d.rows.borrow().iter().any(|(n,_,_)|*n==2),"new close panel must render its own evidence");
 assert_eq!(values(2),[0,13,5,3,0,31]);assert_eq!(values(3),[20,90,110,120,70,20]);assert_eq!(values(4),[60,70,190,0x10102,0x82,2]);assert_eq!(values(5),[0x02720006,0x00350029,0x5001,0x23,0xd0000001]);assert_eq!(values(6),[0x13,1,0xf0000001,0xe0000001,3,0x608]);assert_eq!(values(7),[60,85,90,15,0x301,2]);assert_eq!(values(8),[1,1,1,1,1,15]);assert_eq!(values(9),[0x1f,1,1,4,1,u32::MAX]);assert_eq!(values(10),[1,1,3,1,1]);
 assert_eq!(values(11),[20,21,22,23,190,140]);assert_eq!(values(12),[24,180,181,80,0,2]);assert_eq!(values(13),[u32::MAX,23,16,23,88,72]);assert_eq!(values(14),[0x13,1,7,1,1,1]);assert_eq!(values(15),[3,1,157,9,0,117]);
 assert_eq!(values(16),[40,41,42,43,191,141]);assert_eq!(values(17),[44,181,182,81,0,3]);assert_eq!(values(18),[90,100,24,43,0,80]);assert_eq!(values(19),[0x14,1,8,1,0,1]);assert_eq!(values(20),[3,1,138,9,57,41]);
 assert_eq!(wire(22,0),[0,0,0x01710005,0x00340028,0xf0000000,0x5000,0xe0000000,0x22,0xd0000000,0x00200030,1]);assert_eq!(wire(22,1),[0,1,0x02720006,0x00350029,0xf0000001,0x5001,0xe0000001,0x23,0xd0000001,0x00210031,2]);assert_eq!(wire(24,1),[1,1,0x02720006,0x00350029,0xf0000001,0x5001,0xe0000001,0x23,0xbeef,0x00210031,2]);assert_eq!(wire(25,3),[1,7,0x08780077,0x003b002f,0xf0000007,0x5007,0xe0000007,0x29,0xd0000007,0x00270037,8]);assert_eq!(d.wires.borrow().len(),16);
 assert_eq!(values(26),[40,45,76,80,65,100]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[92,107,2,0xa8,101,202]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_EFS_CLOSE_PANEL_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.ipa_report.as_mut().unwrap().pending_record=true;o.ipa_report.as_mut().unwrap().record_queued=true;o.ipa_report.as_mut().unwrap().pending_message_id=Some(0x35);o.ipa_report.as_mut().unwrap().driver_requests=2;draw(&r,&o);assert_eq!(values(9),[0xdf,1,2,4,1,0x35]);
 o.efs[1].as_mut().unwrap().reservation=Some(Token{owner:8,..b});draw(&r,&o);assert_eq!(values(17),[u32::MAX;6]);assert_eq!(values(18),[u32::MAX;6]);assert_eq!(values(19),[u32::MAX,u32::MAX,u32::MAX,0,0,0]);assert_eq!(values(10)[4],0);
 o.efs[0].as_mut().unwrap().fifo.close=None;o.efs[0].as_mut().unwrap().unread_at_close=None;draw(&r,&o);assert_eq!(values(13),[u32::MAX,u32::MAX,u32::MAX,23,88,u32::MAX]);assert_eq!(values(10)[3],0);
 r.hz=0;draw(&r,&o);assert_eq!(values(11),[u32::MAX;6]);assert_eq!(values(12),[u32::MAX,u32::MAX,u32::MAX,80,0,2]);assert_eq!(values(15),[u32::MAX;6]);r.hz=1000000;
 o.efs=[None;2];o.reads.reads=[None;8];o.ipa_report=None;o.slots=None;o.window=None;o.trace.elf=None;draw(&r,&o);assert_eq!(values(9),[u32::MAX;6]);assert_eq!(values(11),[u32::MAX;6]);assert_eq!(values(13),[u32::MAX;6]);assert_eq!(values(5),[u32::MAX;5]);assert_eq!(wire(22,0)[2..],[u32::MAX;9]);assert_eq!(values(28),[u32::MAX,u32::MAX,0,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual EFS close panel: initial versus later close, independent receipt, exact reservation joins, current versus historical IPA completion, all pool identities, unknowns and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','-Adead_code','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','--cfg','feature="sunfish-ipa-independent-server-experiment"',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
