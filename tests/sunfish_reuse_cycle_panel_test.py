from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_reuse_ack_rx_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_reuse_cycle_view(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();code=code[:code.index(' for i in 0..12')]
    code=code.replace('struct ModemOwner{','struct ModemOwner{cycles:cycle_model::CycleCosts,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{cycles:Default::default(),').replace('impl ModemOwner{','impl ModemOwner{fn reuse_cycle_costs(&self)->&cycle_model::CycleCosts{&self.cycles}')
    source=Path(os.getenv('SUNFISH_REUSE_CYCLE_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_reuse_cycle_io.rs')))
    defs='#[path='+json.dumps(str(ROOT/'rust/src/qcom_reuse_cycle_costs.rs'))+']mod cycle_model;\n'
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod cycle_view;\n')if source.exists()else'impl RuntimeDomain{fn show_reuse_cycle_io(&self,d:&Display,o:&ModemOwner){self.show_reuse_ack_rx_window(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 let snap=|t:u64|cycle_model::CostSnapshot{totals:Some(std::array::from_fn(|i|t*(i as u64+1))),calls:Some(std::array::from_fn(|i|t as u32*(i as u32+1)))};
 for i in 0..12{let head=ack_rx_model::AckRxHead{at:Some(180+i as u64),channel_command:0x80010009,parameter:0x45+i,bytes:64,qrtr:Some(6),meta:None,qmi:Some(0x40021)};o.ack_rx.push(ack_rx_model::AckRxRecord{returned:0x40+i,return_at:Some(160+i as u64),result:2,pre:[i,i+8,8,0],post:[i,i+16,16,0],extra:0,selected:Some([0x10008,1,8]),io:2,cached:true,head_state:1,head:Some(head),..Default::default()});let n=100+u64::from(i)*100;o.cycles.record(i+1,snap(n),snap(n+1));o.cycles.accept(i+1,snap(n+4));o.cycles.consume(i+1,snap(n+10));}
 {let w=o.work.as_mut().unwrap();w.headers[0].as_mut().unwrap().channel=0x8001;w.headers[0].as_mut().unwrap().qrtr=None;w.headers[1].as_mut().unwrap().qrtr=Some([6,0xfffffffe,0xfffffffe]);w.headers[1].as_mut().unwrap().del_client=Some([0xfedcba98,0x12345678]);w.headers[2].as_mut().unwrap().qrtr=Some([6,0xfffffffe,0xfffffffe]);w.headers[2].as_mut().unwrap().del_client=None;}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_reuse_cycle_io(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,12,0,12,12,12]);for phase in 0..4{let sum=[12,36,72,990][phase];assert_eq!(wire(6,phase),[phase as u32,sum,2*sum,3*sum,4*sum,sum,2*sum,3*sum,4*sum]);}
 for i in 0..12{let n=i as u32;assert_eq!(wire(8+i/2,i%2*2),[n+1,0x40+n,60+n,80+n,0x80010009,0x45+n,64,0x40021,1]);assert_eq!(wire(8+i/2,i%2*2+1),[n+1,10,10,30,30,60,60,if i==11{u32::MAX}else{900},if i==11{u32::MAX}else{900}]);}
 assert_eq!(values(14),[40,350,20,20,0,40]);for i in 0..40{let h=o.work.as_ref().unwrap().headers[i].unwrap();let q=h.qrtr;let meta=if i==0||i==2{[u32::MAX;2]}else if i==1{[0xfedcba98,0x12345678]}else{q.map(|q|if q[0]==6{h.del_client.unwrap_or([u32::MAX;2])}else{[q[1],q[2]]}).unwrap_or([u32::MAX;2])};assert_eq!(wire(15+i/4,i%4),[50+i as u32,u32::from(h.tx),(u32::from(h.channel)<<16)|u32::from(h.command),h.parameter,u32::from(h.bytes),q.map_or(u32::MAX,|q|q[0]),meta[0],meta[1],h.qmi.map_or(u32::MAX,|q|(u32::from(q.1)<<16)|u32::from(q.2))]);}assert_eq!(values(25),[12,12,12,11,12,0]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0x1f,1,1,4,1,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_REUSE_CYCLE_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;draw(&r,&o);assert_eq!(wire(6,0)[1],u32::MAX);assert_eq!(wire(8,0)[2],u32::MAX);assert_eq!(wire(8,1)[1],u32::MAX);assert_eq!(wire(8,1)[2],10);r.hz=1000000;
 o.cycles=Default::default();o.cycles.record(u32::MAX,snap(10),snap(11));o.ack_rx=Default::default();o.ack_rx.total=u32::MAX-1;o.ack_rx.push(ack_rx_model::AckRxRecord{returned:0x44,return_at:Some(160),post:[0,8,8,0],head_state:1,head:Some(ack_rx_model::AckRxHead{at:Some(180),channel_command:0x20009,parameter:0x44,bytes:72,qmi:Some(0x40021),..Default::default()}),..Default::default()});draw(&r,&o);assert_eq!(&wire(8,0)[3..8],&[u32::MAX;5],"Rejected saturated ordinal cannot label an RX identity as matched cost evidence");assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 o.cycles=Default::default();o.cycles.record(1,Default::default(),Default::default());o.ack_rx=Default::default();o.ack_rx.push(ack_rx_model::AckRxRecord::default());o.work.as_mut().unwrap().headers[3..].fill(None);draw(&r,&o);assert_eq!(wire(6,0),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(8,1),[1,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(13,3),[u32::MAX;9]);assert_eq!(wire(24,3),[u32::MAX;9]);if std::env::var_os("SUNFISH_REUSE_CYCLE_DIRTY_SECOND").is_some(){pixels[1080*2340+300*1080+50]^=1;}let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(&sparse[..],&pixels[..]);
 o.cycles=Default::default();o.ack_rx=Default::default();o.work=None;draw(&r,&o);assert_eq!(values(2),[0;6]);assert_eq!(wire(8,0),[u32::MAX;9]);assert_eq!(wire(15,0),[u32::MAX;9]);println!("All12cycles/all40headers, exact phase/category totals and valid counts, unknowns/clocks and fresh sparse redraw on both buffers passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_actual_reuse_ack_rx_window').test_actual_reuse_ack_rx_window()
if __name__=='__main__':unittest.main()
