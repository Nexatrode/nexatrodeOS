from pathlib import Path
import ast,json,subprocess,tempfile,unittest
from sunfish_tx3_elf_retry_panel_test import function
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_rx_renderer(self):
  tree=ast.parse((ROOT/'tests/sunfish_ruleset_queued_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_queued_renderer');prefix=[]
  for n in method.body:
   if isinstance(n,ast.AugAssign):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'queued-fixture','exec'),globals(),ns);code=ns['code']
  code=code.replace('struct ModemOwner{','struct ModemOwner{windows:[Option<RxWindow>;2],').replace('impl ModemOwner{','impl ModemOwner{fn ruleset_queued_rx_window(&self,n:usize)->Option<&RxWindow>{self.windows.get(n)?.as_ref()}')
  code=code.replace('#[path=PANEL]mod panel;',r'''
#[derive(Clone,Copy)]struct Header{command:u16,channel:u16,parameter:u32,bytes:u16,qrtr:Option<[u32;3]>,del_client:Option<[u32;2]>}
#[derive(Clone,Copy)]struct Event{at:Option<u64>,tag:u32,tail:u32,unread:u32,early:u32,header:Option<Header>}
#[derive(Clone,Copy)]struct RxWindow{veto:Option<Event>,head:u32,total:u32,omitted:u32,stop:u32,events:[Option<Event>;12]}
#[path=PANEL]mod panel;
''')
  code+=r'''
 for i in 0..8{let t=400+i as u64*10;o.early.reads[i]=Some(Read{peer:Address{port:0x20+i as u32},seq:Some(0x10000000a+i as u64),queued:Some(t+2),published:Some(t+3),done:Some(t+9),close:Some(t+8),..Read::default()});}o.early.total=[4,2];o.early.omitted=[0,0];o.control.done_mask=3;
 for n in 0..2{let v=Event{at:Some(410+n as u64),tag:1,tail:100,unread:104,early:2,header:None};let mut w=RxWindow{veto:Some(v),head:204,total:17,omitted:5,stop:1,events:[None;12]};for i in 0..12{w.events[i]=Some(Event{at:Some(420+i as u64),tag:3,tail:100+i as u32*8,unread:104-i as u32*8,early:0,header:Some(Header{command:9,channel:2,parameter:0x31+i as u32,bytes:72,qrtr:Some([6,0x40+i as u32,0x5000]),del_client:Some([0,0x21+n as u32])})});}o.windows[n]=Some(w);o.queued[n]=Some(Queued{flags:0x1f,writer:Writer{calls:1,rx_veto:1,stop:2,..Default::default()}});}
 r.show_ruleset_queued_rx(&d,&o);let values=|n|d.rows.borrow().iter().rev().find(|(i,_)|*i==n).unwrap().1.clone();assert_eq!(*d.title.borrow(),"RULESET QUEUED RX");assert_eq!(values(4),[312,313,318,319,0x21,0xb]);assert_eq!(values(14),[362,363,368,369,0x26,0x10]);assert_eq!(values(5),[310,104,2,100,204,0x50011]);assert_eq!(values(6),[31,0,0x02000100,1,1,0]);assert_eq!(values(28),[3,0,0]);assert_eq!(d.wires.borrow().len(),48);
 {let wire=d.wires.borrow();for(n,(row,line,v))in wire.iter().enumerate(){let group=n/24;let i=(n%24)/2;assert_eq!((*row,*line),(8+group*10+i/2,(i%2)*2+n%2));if n%2==0{assert_eq!(v,&vec![320+i as u32,3,9,2,0x31+i as u32,72,100+i as u32*8,104-i as u32*8]);}else{assert_eq!(v,&vec![6,0x40+i as u32,0x5000,0,0x21+group as u32,0]);}}}assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_RULESET_RX_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_queued_rx(&d,&o);assert_eq!(values(5)[0],u32::MAX);assert_eq!(values(6)[2],0x02000100);assert_eq!(d.wires.borrow()[0].2[0],u32::MAX);
 o.windows[0].as_mut().unwrap().events=[None;12];o.windows[0].as_mut().unwrap().events[0]=Some(Event{at:None,tag:6,tail:100,unread:4,early:0,header:None});r.hz=1000000;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_queued_rx(&d,&o);assert_eq!(d.wires.borrow()[0].2[2],u16::MAX as u32);assert_eq!(d.wires.borrow()[1].2[..5],[u32::MAX;5]);
 o=ModemOwner::default();d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_queued_rx(&d,&o);assert_eq!(values(6),[0;6]);assert_eq!(values(5),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0]);assert!(d.wires.borrow().is_empty());assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual RX renderer: both complete bounded histories, cursor/metadata/omission/group/outcome fields, absent/partial/clockless and physical buffers passed");
}
'''
  code=code.replace('DISPLAY',json.dumps(str(ROOT/'rust/src/pixel_probe_display.rs'))).replace('CLOCK',function((ROOT/'rust/src/pixel_mpss_runtime.rs').read_text(),'time_from_us')).replace('PARENT',json.dumps(str(ROOT/'rust/src/pixel_mpss_ruleset_schedule.rs'))).replace('PANEL',json.dumps(str(ROOT/'rust/src/pixel_mpss_ruleset_queued_rx.rs')))
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
