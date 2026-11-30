from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_elf_tx4_io_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_queue_io_panel(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();code=code[:code.index(' let draw=')]
    code=code.replace('struct ModemOwner{','struct ModemOwner{costs:Option<cost_model::ElfCheckedCosts>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{costs:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_checked_costs(&self)->Option<&cost_model::ElfCheckedCosts>{self.costs.as_ref()}fn elf_bounded_reserve_status(&self)->[u32;4]{[1,1,1,9]}fn elf_bounded_trace_matches(&self)->bool{self.window.is_some()}')
    code=code.replace('struct ElfFifo{','struct ElfFifo{armed_at:Option<u64>,unread_at_arm:u32,remote_intent:u32,').replace('ElfFifo{fifo:','ElfFifo{armed_at:Some(211),unread_at_arm:104,remote_intent:0x99,fifo:')
    defs='#[path='+json.dumps(str(ROOT/'rust/src/qcom_elf_checked_costs.rs'))+']mod cost_model;\n'
    source=Path(os.getenv('SUNFISH_ELF_QUEUE_IO_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_queue_io_costs.rs')))
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod new_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_queue_io_costs(&self,d:&Display,o:&ModemOwner){self.show_elf_tx4_io(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 let mut c=cost_model::ElfCheckedCosts::new(Some(std::array::from_fn(|i|100+i as u64)),Some(std::array::from_fn(|i|10+i as u32)));c.observe(Some(std::array::from_fn(|i|200+i as u64*3)),Some(std::array::from_fn(|i|20+i as u32*4)));o.costs=Some(c);
 o.rx.as_mut().unwrap().records[23].as_mut().unwrap().io=Some([1230,2460,3690,4678]);o.tx.as_mut().unwrap().last_rx_calls=Some([21,42,63,145]);
 let ep=Pub{transaction:5,bytes:88,calls:55,mask:0xdeadbeef,turn_gates:std::array::from_fn(|i|100+i as u32),grant_gates:std::array::from_fn(|i|200+i as u32),ack:PubAck{sent:301,blocked:302,done_ahead:303,ads_ahead:304,max_age:Some(19)}};
 o.window.as_mut().unwrap().writer=Writer{first:Some(170),last:Some(208),total:Some(25),max_gap:Some(8),passes:10,timed:9,omitted:2,finished:true,active:true,regressed:false,publication:Some(ep),records:std::array::from_fn(|i|Some(Rec{start:Some(171+i as u64*4),end:Some(174+i as u64*4),command:if i==0{u16::MAX}else if i==7{0}else{9},kind:if i==0{u8::MAX}else{4},flags:if i==0{u8::MAX}else{3},transaction:if i==0{u16::MAX}else{5},parameter:if i==7{0}else{0x100+i as u32},result:if i==7{0}else{1}}))};
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_queue_io_costs(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,1,1,1,1,1]);assert_eq!(values(3),[20,90,110,120,70,20]);assert_eq!(values(4),[70,108,25,8,u32::MAX,2]);assert_eq!(values(5),[10,9,2,3,55,0xdeadbeef]);assert_eq!(values(6),[100,101,102,103,104,105]);assert_eq!(values(7),[106,107,200,201,202,203]);assert_eq!(values(8),[204,205,206,207,208,209]);assert_eq!(values(9),[210,211,301,302,303,304]);assert_eq!(values(10),[19,5,88,111,1,0]);
 for i in 0..8{let v=o.window.as_ref().unwrap().writer.records[i].unwrap();assert_eq!(wire(11+i/4,i%4),[71+i as u32*4,74+i as u32*4,u32::from(v.command),u32::from(v.kind),u32::from(v.flags),u32::from(v.transaction),v.parameter,u32::from(v.result)]);assert_eq!(values(13+i),[108+i as u32*2,10+i as u32*3]);}
 assert_eq!(values(21),[678,678,105,105]);assert_eq!(values(22),[112,115,118,0x70,119,120]);assert_eq!(values(23),[111,104,0x99,1,24,0]);assert_eq!(values(24),[200,0,0x22,8,1,0]);assert_eq!(values(25),[230,460,690,678,171,2058]);assert_eq!(values(26),[11,22,33,105,20,12]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0x1f,1,1,4,1,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_QUEUE_IO_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.costs.as_mut().unwrap().last=Some([1;8]);o.costs.as_mut().unwrap().last_calls=Some([u32::MAX;8]);draw(&r,&o);assert_eq!(values(13),[u32::MAX;2]);assert_eq!(values(20),[u32::MAX;2]);assert_eq!(values(21),[678,u32::MAX,105,u32::MAX]);
 o.costs=None;r.hz=0;draw(&r,&o);assert_eq!(values(3),[u32::MAX;6]);assert_eq!(wire(11,0)[..2],[u32::MAX;2]);assert_eq!(wire(11,0)[2],u32::from(u16::MAX));assert_eq!(values(13),[u32::MAX;2]);r.hz=1000000;o.window=None;o.ef=None;o.rx=None;o.tx=None;o.ipa=None;draw(&r,&o);assert_eq!(values(2),[0,1,0,u32::MAX,0,0]);assert_eq!(values(5),[0,0,0,0,u32::MAX,u32::MAX]);assert_eq!(wire(11,0),[u32::MAX;8]);assert_eq!(values(21),[u32::MAX;4]);assert_eq!(values(24),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0]);assert_eq!(values(28),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual queue/IO panel: existing writer widths, synthetic marker/omissions, gates, eight detail/domain mappings, sums, unknowns/regressions and both physical buffers passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_actual_tx4_io_panel').test_actual_tx4_io_panel()
if __name__=='__main__':unittest.main()
