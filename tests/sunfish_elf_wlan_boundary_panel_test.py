"""Actual ELF boundary renderer, exact envelope, admission owners and both buffers."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
from sunfish_elf_window_panel_test import function
ROOT=Path(__file__).resolve().parents[1]
class BoundaryPanel(unittest.TestCase):
 def test_actual_renderer(self):
  tree=ast.parse((ROOT/'tests/sunfish_elf_window_panel_test.py').read_text())
  code=next(n.value for n in ast.walk(tree)if isinstance(n,ast.Constant)and isinstance(n.value,str)and 'use std::cell::RefCell;'in n.value)
  code=code[:code.index(' r.show_tftp_completion(&d,&o);assert_eq!')]
  code=code.replace('s.len()<=32','s.len()<=40').replace('struct Address{port:u32}','struct Address{node:u32,port:u32}').replace('Address{port:','Address{node:0,port:')
  code=code.replace('struct Exchange{','struct Exchange{source:Address,destination:Address,transaction:u16,wire_bytes:u16,').replace('struct Credit{','struct Credit{remote_intent:Option<u32>,')
  code=code.replace('struct ModemOwner{','#[derive(Clone,Copy)]struct ElfFifo{fifo:Fifo,core_done_at:Option<u64>}\nstruct ModemOwner{ef:Option<ElfFifo>,')
  code=code.replace('impl ModemOwner{','impl ModemOwner{fn elf_reply_fifo(&self)->Option<ElfFifo>{self.ef}fn remote_server(&self,i:usize)->Option<()>{[0,31,32,63].contains(&i).then_some(())}')
  code=code.replace('let mut o=ModemOwner{trace,','let mut o=ModemOwner{ef:None,trace,')
  code+=r'''
 o.trace.elf_exchange=Some(Exchange{source:Address{node:1,port:0x6000},destination:Address{node:0,port:0x55},transaction:0x1234,wire_bytes:88,confirm_rx:1,qmi_matches_reference:true,completed:true,host_credit:Some(Credit{remote_intent:Some(0x44),requested:true,completed:true,before_reply:None})});
 o.ef=Some(ElfFifo{fifo:Fifo{peer_tail_at:Some(212),completion:Some(RxDone{last_absent:Some(215),first_visible:Some(218),bytes_ahead:Some(0x70)}),finished:true,history_evictions:0},core_done_at:Some(219)});
 r.show_elf_wlan_boundary(&d,&o);assert_eq!(values(3),[20,90,110,120]);assert_eq!(values(10),[10,5,5,50]);assert_eq!(values(11),[60,0x101,2,25]);assert_eq!(values(12),[3,0x3b,7,4]);assert_eq!(values(13),[4,0x28,u32::MAX,4]);assert_eq!(values(14),[70,0x201,2,1]);assert_eq!(values(17),[90,1,0,3]);assert_eq!(values(18),[80,3,7,0x30101]);assert_eq!(values(20),[120,5,7,0x60200]);assert_eq!(values(21),[u32::MAX;4]);
 assert_eq!(values(23),[1,0x6000,0,0x55,0x1234,88]);assert_eq!(values(24),[0,1,1,1,1,7]);assert_eq!(values(25),[112,115,118,0x70,119,120]);assert_eq!(values(26),[0,2,0,0,0,0]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[5,5,0x75,0x75,15]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_BOUNDARY_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.trace.elf_exchange.as_mut().unwrap().host_credit=None;o.trace.elf_exchange.as_mut().unwrap().qmi_matches_reference=false;d.rows.borrow_mut().clear();r.show_elf_wlan_boundary(&d,&o);assert_eq!(values(24),[0,1,1,1,0,u32::MAX]);
 r.hz=0;d.rows.borrow_mut().clear();r.show_elf_wlan_boundary(&d,&o);assert_eq!(values(25),[u32::MAX,u32::MAX,u32::MAX,0x70,u32::MAX,u32::MAX]);assert_eq!(values(23),[1,0x6000,0,0x55,0x1234,88]);
 r.hz=1000000;o.trace.elf=None;o.trace.elf_exchange=None;o.window=None;o.ef=None;d.rows.borrow_mut().clear();r.show_elf_wlan_boundary(&d,&o);assert_eq!(values(23),[u32::MAX;6]);assert_eq!(values(24),[u32::MAX;6]);assert_eq!(values(25),[u32::MAX;6]);assert_eq!(values(26),[0;6]);assert_eq!(values(17),[u32::MAX;4]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 println!("Actual ELF boundary renderer: distinct route/txn/length, response semantics, receipt identities, high-slot live count, clockless/absent and both physical buffers passed");
}
'''
  source=os.getenv('SUNFISH_ELF_BOUNDARY_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_wlan_boundary.rs'))
  for key,value in [('DISPLAY',json.dumps(str(ROOT/'rust/src/pixel_probe_display.rs'))),('PACKED',function((ROOT/'rust/src/pixel_mpss_runtime_diagnostic.rs').read_text(),'packed_counts')),('CLOCK',function((ROOT/'rust/src/pixel_mpss_runtime.rs').read_text(),'time_from_us')),('PANEL',json.dumps(source))]:code=code.replace(key,value)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
