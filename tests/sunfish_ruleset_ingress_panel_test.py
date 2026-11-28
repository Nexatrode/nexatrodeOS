from pathlib import Path
import ast,json,subprocess,tempfile,unittest
from sunfish_tx3_elf_retry_panel_test import function
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_ingress_renderer(self):
  tree=ast.parse((ROOT/'tests/sunfish_ruleset_control_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_control_renderer');prefix=[]
  for n in method.body:
   if isinstance(n,ast.AugAssign):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'control-fixture','exec'),globals(),ns);code=ns['code']
  code=code.replace('struct Read{','struct Read{remote_intent:u32,').replace('struct ModemOwner{','struct ModemOwner{ing:[Option<IR>;2],').replace('impl ModemOwner{','impl ModemOwner{fn ruleset_ingress_report(&self,n:usize)->Option<&IR>{self.ing.get(n)?.as_ref()}')
  code=code.replace('#[path=PANEL]mod panel;',r'''
#[derive(Clone,Copy,Default)]struct Work{checks:u64,ticks:[u64;3],missing:u64,rx:[u64;5],tx:[u64;5],overflow:bool}
#[derive(Clone,Copy,Default)]struct IR{record:Option<u64>,accepted:Option<u64>,bounds:Option<RX>,work:Option<Work>,end:Option<u64>,checked_head:Option<u32>,evictions:u32,breaks:u32,context:[Option<Entry>;8],cached:bool}
#[path=PANEL]mod panel;
''')
  code+=r'''
 for i in 0..8{let t=400+i as u64*10;o.early.reads[i]=Some(Read{peer:Address{port:0x20+i as u32},seq:Some(0x10000000a+i as u64),remote_intent:0x30+i as u32,received:Some(t),published:Some(t+3),done:Some(t+9),close:Some(t+8),..Read::default()});}
 o.early.total=[4,2];o.early.omitted=[0,0];o.control.total=212;o.control.omitted=148;o.control.rx=92;o.control.tx=120;o.control.done_mask=3;
 for n in 0..2{let seq=[0x10000000b,0x100000010][n];let accepted=410+n as u64*50;let w=Work{checks:4,ticks:[1,2,3],missing:0,rx:[1,2,3,4,5],tx:[5,4,3,2,1],overflow:false};o.ing[n]=Some(IR{record:Some(seq),accepted:Some(accepted),bounds:Some(RX{last_absent:Some(accepted-20),first_visible:Some(accepted-10),bytes_ahead:Some(24),..RX::default()}),work:Some(w),end:Some(0x100000000+80+n as u64),checked_head:Some(5000+n as u32),evictions:3,breaks:0,..IR::default()});
  for i in 0..8{o.ing[n].as_mut().unwrap().context[i]=Some(Entry{at:Some(accepted-30+i as u64),flags:1,command:8,channel:1,parameter:i as u32,bytes:8,tag:15,..Entry::default()});}
  o.rw[n]=Some(RW{record:seq,intent:0x31+n as u32,fifo:FF{peer_tail_at:Some(420+n as u64),completion:Some(RX{first_visible:Some(440+n as u64),..RX::default()})}});
 }
 o.ef=Some(EF{fifo:FF{peer_tail_at:Some(350),completion:Some(RX{first_visible:Some(370),..RX::default()})}});
 let values=|n|d.rows.borrow().iter().find(|(i,_)|*i==n).unwrap().1.clone();r.show_ruleset_ingress(&d,&o);assert_eq!(*d.title.borrow(),"RULESET INGRESS COSTS");assert_eq!(d.rows.borrow().len(),21);
 assert_eq!(values(2),[0,3,212,148,92,120]);assert_eq!(values(3),[0x21,0xb,1,0x31,13,5000]);assert_eq!(values(4),[290,300,310,313,320,318]);assert_eq!(values(5),[340,319,10,6,4,0]);assert_eq!(values(6),[1,2,3,4,0,0]);assert_eq!(values(7),[1,2,3,4,5,15]);assert_eq!(values(8),[5,4,3,2,1,15]);assert_eq!(values(9),[80,1,5000,24,3,0]);assert_eq!(values(10),[0x26,0x10,1,0x36,13,5001]);assert_eq!(values(11),[340,350,360,363,321,368]);assert_eq!(values(12),[341,369,10,6,4,0]);assert_eq!(values(23),[309,308,329,328,339,338]);assert_eq!(values(24),[1,1,2,3,1,0x35]);assert_eq!(values(25),[220,250,270,230,1,3]);assert_eq!(values(26),[21,25,4,1,1,0]);assert_eq!(values(27),[0x7fffffff,0,0,0,3]);assert_eq!(values(28),[0,0,0,0,1]);
 {let x=d.wires.borrow();assert_eq!(x.len(),16);for(i,(row,line,v))in x.iter().enumerate(){let n=i/8;assert_eq!((*row,*line),((if n==0{18}else{21})+(i%8)/4,i%4));assert_eq!(&v[1..6],&[1,8,1,(i%8)as u32,8]);}}
 assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_RULESET_INGRESS_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.ing[0].as_mut().unwrap().record=Some(999);d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_ingress(&d,&o);assert_eq!(values(2)[1],2);assert_eq!(&values(4)[..3],&[u32::MAX;3]);assert_eq!(&values(3)[4..],&[0,u32::MAX]);assert_eq!(d.wires.borrow().len(),8);
 o.ing[0].as_mut().unwrap().record=Some(0x10000000b);o.ing[0].as_mut().unwrap().bounds=None;o.ing[0].as_mut().unwrap().work=None;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_ingress(&d,&o);assert_eq!(values(3)[4],1);assert_eq!(&values(5)[2..],&[u32::MAX;4]);assert_eq!(&values(7),&[u32::MAX;6]);assert_eq!(values(28)[0],1);
 o.ing[1].as_mut().unwrap().work.as_mut().unwrap().missing=1;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_ingress(&d,&o);assert_eq!(values(13)[3],u32::MAX);assert_eq!(values(13)[4],1);
 r.hz=0;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_ingress(&d,&o);assert!(d.wires.borrow().iter().all(|(_,_,v)|v[0]==u32::MAX));assert_eq!(values(14),[1,2,3,4,5,15]);
 o=ModemOwner::default();r.hz=1000000;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_ingress(&d,&o);assert_eq!(values(2),[0;6]);assert_eq!(&values(4),&[u32::MAX;6]);assert!(d.wires.borrow().is_empty());assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 println!("Actual ingress panel: both exact reports, all stage/counter/position fields,16 context records, lost/faulted/mismatched/clockless projections and both framebuffers passed");
}
'''
  code=code.replace('DISPLAY',json.dumps(str(ROOT/'rust/src/pixel_probe_display.rs'))).replace('CLOCK',function((ROOT/'rust/src/pixel_mpss_runtime.rs').read_text(),'time_from_us')).replace('PANEL',json.dumps(str(ROOT/'rust/src/pixel_mpss_ruleset_ingress.rs')))
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
