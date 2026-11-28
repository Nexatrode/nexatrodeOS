from pathlib import Path
import ast,json,subprocess,tempfile,unittest
from sunfish_tx3_elf_retry_panel_test import function
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_schedule_renderer(self):
  tree=ast.parse((ROOT/'tests/sunfish_ruleset_ingress_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_ingress_renderer');prefix=[]
  for n in method.body:
   if isinstance(n,ast.AugAssign):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'ingress-fixture','exec'),globals(),ns);code=ns['code']
  code=code.replace('struct Read{','struct Read{local_port:u32,dispatched:Option<u64>,attempts:u32,waits:[u32;2],timeout_ms:u32,').replace('struct ModemOwner{','struct ModemOwner{schedule:[Option<Schedule>;2],').replace('impl ModemOwner{','impl ModemOwner{fn ruleset_schedule(&self,n:usize)->Option<&Schedule>{self.schedule.get(n)?.as_ref()}')
  code=code.replace('#[path=PANEL]mod panel;',r'''
#[derive(Clone,Copy,Default)]struct Turn{at:Option<u64>,flags:u32,command:u32,result:u32,kind:u32,peer:u32,sequence:Option<u64>}
#[derive(Default)]struct Schedule{record:Option<u64>,passes:u32,fit:u32,ready:u32,first:Option<u64>,first_ready:Option<u64>,last:Option<u64>,first_mask:u32,commands:[u32;6],results:[u32;6],turns:[Option<Turn>;8],omitted:u32,incomplete:u32}
impl Schedule{fn matches_read(&self,r:&Read)->bool{self.record.is_none_or(|v|Some(v)==r.seq)}}
#[path=PANEL]mod panel;
''')
  code+=r'''
 for i in 0..8{let t=400+i as u64*10;o.early.reads[i]=Some(Read{peer:Address{port:0x20+i as u32},seq:Some(0x10000000a+i as u64),remote_intent:0x30+i as u32,received:Some(t),dispatched:Some(t+1),queued:Some(t+2),published:Some(t+3),done:Some(t+9),close:Some(t+8),flags:0xbf,timeout_ms:1000,attempts:3,waits:[1,1],..Read::default()});}
 o.early.total=[4,2];o.early.omitted=[0,0];o.control.rx=92;o.control.tx=119;o.control.done_mask=3;
 for(n,index)in [1,6].iter().enumerate(){let seq=o.early.reads[*index].unwrap().seq;let mut q=Schedule{record:seq,passes:12,fit:10,ready:7,first:Some(411),first_ready:Some(412),last:Some(413),first_mask:31,commands:[1,2,3,4,5,1],results:[16,2,1,3,4,1],omitted:4,incomplete:0,..Default::default()};for i in 0..8{q.turns[i]=Some(Turn{at:Some(420+i as u64),flags:0x81f,command:9,result:1,kind:6,peer:0x21+n as u32,sequence:seq});}o.schedule[n]=Some(q);o.rw[n]=Some(RW{record:seq.unwrap(),intent:0x31,fifo:FF{peer_tail_at:Some(440),completion:Some(RX{first_visible:Some(450),..RX::default()})}});o.ing[n]=Some(IR{record:seq,accepted:Some(410),bounds:Some(RX{first_visible:Some(400),..RX::default()}),..IR::default()});}
 let values=|n|d.rows.borrow().iter().find(|(i,_)|*i==n).unwrap().1.clone();r.show_ruleset_schedule(&d,&o);assert_eq!(*d.title.borrow(),"RULESET REPLY SCHEDULING");assert_eq!(values(2),[0,4,0,92,119,3]);assert_eq!(values(3),[0x21,0xb,1,0x31,0xbf,1000]);assert_eq!(values(4),[310,311,312,313,340,318]);assert_eq!(values(5),[3,1,1,12,10,7]);assert_eq!(values(6),[311,312,313,31,4,0]);assert_eq!(values(7),[1,2,3,4,5,1]);assert_eq!(values(8),[16,2,1,3,4,1]);assert_eq!(values(12)[0],0x26);assert_eq!(values(21),[10,10,319,369]);assert_eq!(values(22),[309,308,329,328,339,338]);assert_eq!(values(23),[210,220,u32::MAX,230,1,3]);assert_eq!(values(25),[15,21,25,1,1]);assert_eq!(values(26),[0x7fffffff,0,0,0]);assert_eq!(values(27),[350,350]);assert_eq!(values(28),[1,1,0x20,0,0xa,1]);
 {let w=d.wires.borrow();assert_eq!(w.len(),16);for(i,(row,line,v))in w.iter().enumerate(){assert_eq!((*row,*line),(10+(i/8)*9+(i%8)/4,i%4));assert_eq!(&v[1..5],&[0x81f,9,1,6]);assert_eq!(&v[6..],&[if i<8{0xb}else{0x10},1]);}}
 assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);if let Ok(p)=std::env::var("SUNFISH_RULESET_SCHEDULE_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.schedule[0].as_mut().unwrap().record=Some(999);d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_schedule(&d,&o);assert_eq!(values(28),[0,1,0x20,0,0xa,1]);assert_eq!(values(7),[u32::MAX;6]);assert_eq!(d.wires.borrow().len(),8);
 r.hz=0;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_schedule(&d,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(values(14),[3,1,1,12,10,7]);
 o=ModemOwner::default();r.hz=1000000;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_schedule(&d,&o);assert_eq!(values(28),[0,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(3),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,0,u32::MAX]);assert!(d.wires.borrow().is_empty());assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual schedule renderer: all phase/count/turn fields, original full sequence joins, clockless and mismatch suppression, both physical buffers passed");
}
'''
  code=code.replace('DISPLAY',json.dumps(str(ROOT/'rust/src/pixel_probe_display.rs'))).replace('CLOCK',function((ROOT/'rust/src/pixel_mpss_runtime.rs').read_text(),'time_from_us')).replace('PANEL',json.dumps(str(ROOT/'rust/src/pixel_mpss_ruleset_schedule.rs')))
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
