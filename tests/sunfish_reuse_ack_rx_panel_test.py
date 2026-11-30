from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_tx4_publication_chain_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_reuse_ack_rx_window(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();code=code[:code.index(' {let t=o.trace.txn4')]
    code=code.replace('struct ModemOwner{','struct ModemOwner{ack_rx:ack_rx_model::ReuseAckRxTrace,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{ack_rx:Default::default(),').replace('impl ModemOwner{','impl ModemOwner{fn reuse_ack_rx_trace(&self)->&ack_rx_model::ReuseAckRxTrace{&self.ack_rx}')
    source=Path(os.getenv('SUNFISH_REUSE_ACK_RX_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_reuse_ack_rx_window.rs')))
    defs='#[path='+json.dumps(str(ROOT/'rust/src/qcom_reuse_ack_rx_trace.rs'))+']mod ack_rx_model;\n'
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod reuse_view;\n')if source.exists()else'impl RuntimeDomain{fn show_reuse_ack_rx_window(&self,d:&Display,o:&ModemOwner){self.show_tx4_publication_chain(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 for i in 0..12{let head=ack_rx_model::AckRxHead{at:if i==2{None}else{Some(180+i as u64)},channel_command:0x80010009,parameter:0x45+i,bytes:64,qrtr:Some(6),meta:if i==2{None}else{Some([0xfedcba98,i])},qmi:Some(0x40021)};o.ack_rx.push(ack_rx_model::AckRxRecord{returned:0x40+i,return_at:Some(160+i as u64),result:2,pre:[i,i+8,8,0],post:[i,i+16,16,0],extra:0,selected:Some([0x10008,1,8]),io:2,cached:i%2==0,head_state:1,head:Some(head),..Default::default()});}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_reuse_ack_rx_window(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,12,0,6,6,0]);
 for i in 0..12{let n=i as u32;for lane in 0..3{let v=wire(7+(i*3+lane)/4,(i*3+lane)%4);assert_eq!(v,match lane{0=>vec![n+1,0x40+n,60+n,2,n,n+8,8,0,0],1=>vec![0x10008,1,8,2,u32::from(i%2==0),n,n+16,16,0],_=>vec![1,if i==2{u32::MAX}else{80+n},0x80010009,0x45+n,64,6,if i==2{u32::MAX}else{0xfedcba98},if i==2{u32::MAX}else{n},0x40021]});}}
 assert_eq!(values(16),[40,350,20,20,0,40]);for i in 0..40{let h=o.work.as_ref().unwrap().headers[i].unwrap();assert_eq!(wire(17+i/4,i%4)[3],h.parameter);}assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[0x1f,1,1,4,1,u32::MAX]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_REUSE_ACK_RX_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;draw(&r,&o);assert_eq!(wire(7,0)[2],u32::MAX);assert_eq!(wire(7,2)[1],u32::MAX);r.hz=1000000;
 o.ack_rx=Default::default();o.ack_rx.push(ack_rx_model::AckRxRecord::default());o.work.as_mut().unwrap().headers[3..].fill(None);draw(&r,&o);assert_eq!(wire(7,2),[4,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(15,3),[u32::MAX;9]);assert_eq!(wire(26,3),[u32::MAX;9]);if std::env::var_os("SUNFISH_REUSE_ACK_RX_DIRTY_SECOND").is_some(){pixels[1080*2340+300*1080+50]^=1;}let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(&sparse[..],&pixels[..]);
 o.work=None;o.old.target=None;o.window=None;o.ack_rx=Default::default();draw(&r,&o);assert_eq!(values(2),[0;6]);assert_eq!(wire(7,0),[u32::MAX;9]);assert_eq!(wire(17,0),[u32::MAX;9]);assert_eq!(values(16),[u32::MAX,u32::MAX,0,0,0,0]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("All12 opportunity records, all40 headers, full-width channel/DEL unknowns, clocks, clean sparse redraw and both buffers passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_actual_tx4_publication_chain').test_actual_tx4_publication_chain()
if __name__=='__main__':unittest.main()
