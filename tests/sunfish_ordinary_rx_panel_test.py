from pathlib import Path
import json,os,subprocess,unittest
from unittest.mock import patch
import sunfish_reuse_cycle_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_ordinary_view(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    args=list(args)+['--cfg','feature="sunfish-ordinary-rx-return"']
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();code=code[:code.index(' let snap=')]
    code=code.replace('struct ModemOwner{','struct ModemOwner{ordinary:ordinary_model::OrdinaryRx,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{ordinary:Default::default(),').replace('impl ModemOwner{','impl ModemOwner{fn ordinary_rx_trace(&self)->&ordinary_model::OrdinaryRx{&self.ordinary}')
    source=Path(os.getenv('SUNFISH_ORDINARY_RX_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_ordinary_rx.rs')))
    defs='#[path='+json.dumps(str(ROOT/'rust/src/qcom_ordinary_rx.rs'))+']mod ordinary_model;\n'
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod ordinary_view;\n')if source.exists()else'impl RuntimeDomain{fn show_ordinary_rx(&self,d:&Display,o:&ModemOwner){self.show_reuse_cycle_io(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 let snap=|t:u64|cycle_model::CostSnapshot{epoch:Some(0),totals:Some(std::array::from_fn(|i|t*(i as u64+1))),calls:Some(std::array::from_fn(|i|t as u32*(i as u32+1)))};
 for i in 0..12{let id=0x40+i;o.ordinary.begin_poll();let n=o.ordinary.copied(ordinary_model::OrdinaryInput{position:i*72,bytes:72,head:Some([0x80010009,id,72,6,if i==2{u32::MAX}else{0xfedcba98},if i==2{u32::MAX}else{i},0x40021]),data:Some((id,true))});let t=100+u64::from(i)*100;o.cycles.record(n,snap(t),snap(t+1));o.ordinary.tail(i*72,72);o.cycles.accept(n,snap(t+10));o.ordinary.returned(id,14);o.cycles.consume(n,snap(t+30));}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_ordinary_rx(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,12,12,0,12,12]);for phase in 0..3{let sum=[12,108,240][phase];assert_eq!(wire(6,phase),[phase as u32,sum,2*sum,3*sum,4*sum,sum,2*sum,3*sum,4*sum]);}
 for i in 0..12{let n=i as u32;assert_eq!(wire(9+i/2,i%2*2),[n+1,n*72,0x80010009,0x40+n,72,6,if i==2{u32::MAX}else{0xfedcba98},if i==2{u32::MAX}else{n},0x40021]);assert_eq!(wire(9+i/2,i%2*2+1),[n+1,15,14,10,10,90,90,200,200]);for phase in 0..3{let d=[1,9,20][phase];assert_eq!(wire(17+(i*3+phase)/4,(i*3+phase)%4),[n+1,d,2*d,3*d,4*d,d,2*d,3*d,4*d]);}}
 assert_eq!(values(7),[0;6]);assert_eq!(values(26),[12,12,12,12,0,0]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ORDINARY_RX_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;draw(&r,&o);assert_eq!(wire(6,0)[1],u32::MAX);assert_eq!(wire(9,1)[3],u32::MAX);assert_eq!(wire(9,1)[4],10);r.hz=1000000;
 o.ordinary=Default::default();o.cycles=Default::default();o.ordinary.begin_poll();let n=o.ordinary.copied(ordinary_model::OrdinaryInput{position:0x3ff8,bytes:8,head:None,data:None});o.cycles.record(n,Default::default(),Default::default());draw(&r,&o);assert_eq!(wire(9,0),[1,0x3ff8,u32::MAX,u32::MAX,8,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(9,1),[1,33,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(14,3),[u32::MAX;9]);assert_eq!(wire(25,3),[u32::MAX;9]);if std::env::var_os("SUNFISH_ORDINARY_RX_DIRTY_SECOND").is_some(){pixels[1080*2340+300*1080+50]^=1;}let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(&sparse[..],&pixels[..]);
 o.ordinary=Default::default();o.cycles=Default::default();draw(&r,&o);assert_eq!(values(2),[0;6]);assert_eq!(wire(9,0),[u32::MAX;9]);assert_eq!(wire(17,0),[u32::MAX;9]);println!("All12 raw copied records/36 detailed phases, full IDs/unknown metadata/clocks and both sparse buffers passed");
}
'''
    path.write_text(code)
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_actual_reuse_cycle_view').test_actual_reuse_cycle_view()
if __name__=='__main__':unittest.main()
