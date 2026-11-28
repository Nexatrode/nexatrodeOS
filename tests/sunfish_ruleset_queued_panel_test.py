from pathlib import Path
import ast,json,subprocess,tempfile,unittest
from sunfish_tx3_elf_retry_panel_test import function
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_queued_renderer(self):
  tree=ast.parse((ROOT/'tests/sunfish_ruleset_schedule_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_schedule_renderer');prefix=[]
  for n in method.body:
   if isinstance(n,ast.AugAssign):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'schedule-fixture','exec'),globals(),ns);code=ns['code'].replace('assert!(!self.rows.borrow().iter().any(|(i,_)|*i==n));','assert!([2,26,28].contains(&n)||!self.rows.borrow().iter().any(|(i,_)|*i==n));')
  code=code.replace('struct ModemOwner{','struct ModemOwner{queued:[Option<Queued>;2],').replace('impl ModemOwner{','impl ModemOwner{fn ruleset_queued_turn_trace(&self,n:usize)->Option<Queued>{self.queued.get(n).copied().flatten()}')
  code=code.replace('#[path=PANEL]mod panel;',r'''
#[derive(Clone,Copy,Default)]struct Writer{calls:u32,writes:u32,rx_veto:u32,blocked:u32,stop:u32,commands:[u16;4]}
#[derive(Clone,Copy,Default)]struct Queued{flags:u32,writer:Writer}
#[path=PARENT]mod parent;
#[path=PANEL]mod panel;
''')
  code+=r'''
 for i in 0..8{let t=400+i as u64*10;o.early.reads[i]=Some(Read{peer:Address{port:0x20+i as u32},seq:Some(0x10000000a+i as u64),remote_intent:0x30+i as u32,received:Some(t),dispatched:Some(t+1),queued:Some(t+2),published:Some(t+3),done:Some(t+9),close:Some(t+8),flags:0xbf,timeout_ms:1000,attempts:3,waits:[1,1],..Read::default()});}o.early.total=[4,2];o.early.omitted=[0,0];o.control.rx=94;o.control.tx=123;o.control.done_mask=3;
 for(n,index)in [1,6].iter().enumerate(){let seq=o.early.reads[*index].unwrap().seq;let mut q=Schedule{record:seq,passes:8,fit:8,ready:8,first:Some(411),first_ready:Some(411),last:Some(420),first_mask:31,commands:[1,1,1,0,0,1],results:[4,0,0,0,0,0],omitted:0,incomplete:0,..Default::default()};for i in 0..8{q.turns[i]=Some(Turn{at:Some(420+i as u64),flags:0x81f,command:9,result:1,kind:6,peer:0x21+n as u32,sequence:seq});}o.schedule[n]=Some(q);o.rw[n]=Some(RW{record:seq.unwrap(),intent:0x31,fifo:FF{peer_tail_at:Some(440),completion:Some(RX{first_visible:Some(450),..RX::default()})}});}
 o.queued[0]=Some(Queued{flags:0x17,writer:Writer{calls:1,writes:4,stop:1,commands:[6,5,8,9],..Default::default()}});o.queued[1]=Some(Queued{flags:0x17,writer:Writer{calls:1,writes:1,stop:1,commands:[9,0,0,0],..Default::default()}});
 r.show_ruleset_schedule(&d,&o);let baseline=d.rows.borrow().clone();let wires=d.wires.borrow().clone();d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_queued(&d,&o);let values=|n|d.rows.borrow().iter().rev().find(|(i,_)|*i==n).unwrap().1.clone();assert_eq!(*d.title.borrow(),"RULESET QUEUED WRITER");for(n,v)in baseline.iter().filter(|(n,_)|![2,26,28].contains(n)){assert_eq!(&values(*n),v);}assert_eq!(*d.wires.borrow(),wires);assert_eq!(values(2),[0,4,3,0x20,0xa,1]);assert_eq!(values(26),[0x7fffffff,0,0,0,0]);assert_eq!(values(28),[0x17,0x09080506,0x01000004,0x17,9,0x01000001]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_RULESET_QUEUED_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.queued[0]=Some(Queued{flags:0x17,writer:Writer{calls:1,rx_veto:1,stop:2,..Default::default()}});o.queued[1]=Some(Queued{flags:0x17,writer:Writer{calls:1,blocked:1,stop:3,commands:[u16::MAX,0,0,0],..Default::default()}});d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_queued(&d,&o);assert_eq!(values(28),[0x17,0,0x02000100,0x17,255,0x03010000]);r.hz=0;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_queued(&d,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(values(28)[2],0x02000100);o.queued=[None,None];d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ruleset_queued(&d,&o);assert_eq!(values(28),[0;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual queued panel: inherited timing/selection fields and wires, policy flags/group command/results, blocked/RX-veto/clockless/absent outcomes, both physical buffers passed");
}
'''
  code=code.replace('DISPLAY',json.dumps(str(ROOT/'rust/src/pixel_probe_display.rs'))).replace('CLOCK',function((ROOT/'rust/src/pixel_mpss_runtime.rs').read_text(),'time_from_us')).replace('PARENT',json.dumps(str(ROOT/'rust/src/pixel_mpss_ruleset_schedule.rs'))).replace('PANEL',json.dumps(str(ROOT/'rust/src/pixel_mpss_ruleset_queued.rs')))
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
