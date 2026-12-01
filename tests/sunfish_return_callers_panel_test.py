from pathlib import Path
import os,subprocess,unittest
from unittest.mock import patch
import sunfish_ordinary_work_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_all_sites_five_columns_pending_unknowns_and_both_sparse_buffers(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    args=list(args)+['--cfg','feature="sunfish-return-sample-callers"'];p=next(Path(x)for x in args if str(x).endswith('/panel.rs'));s=p.read_text();s=s[:s.index(' let snap=')];s=s.replace('struct ModemOwner{','struct ModemOwner{sites:ordinary_model::ReturnSampleSites,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{sites:Default::default(),').replace('impl ModemOwner{','impl ModemOwner{fn return_sample_sites(&self)->&ordinary_model::ReturnSampleSites{&self.sites}')
    s+=r'''
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_return_callers(&d,o);};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();
 o.ordinary.record_return_sample(None,&mut o.sites);
 for i in 0..12{let id=i+1;o.ordinary.begin_poll();o.ordinary.copied(ordinary_model::OrdinaryInput{position:i*72,bytes:72,head:Some([0x20009,id,72,1,0x80000000+i,0x5000,u32::MAX]),data:Some((id,true))});o.ordinary.tail(i*72,72);for k in 0..32{o.ordinary.record_return_sample(Some([0x80010000+k,0xfedc0000+k]),&mut o.sites);}o.ordinary.record_return_sample(None,&mut o.sites);let r=o.ordinary.records[i as usize].as_mut().unwrap();r.work[2]=Some([100;4]);r.work[3]=Some([136,136,102,104]);o.ordinary.returned(id,6);}
 draw(&r,&o);assert_eq!(values(2),[0,12,0,5,0,32]);assert_eq!(values(10),[8,9,10,11,12]);for i in 0..32{assert_eq!(wire(12+i/4,i%4),[i as u32+1,0x80010000+i as u32,0xfedc0000+i as u32,5,1,1,1,1,1]);}assert_eq!(wire(7,0),[8,8,1,0x80000007,0x5000,15,6,33,1]);assert_eq!(wire(7,1),[8,36,36,2,4,3,8,7*72,78]);assert_eq!(values(20),[396,1,12,32,5,7]);assert_eq!(values(21),[180,180,10,20,165,5]);assert_eq!(values(22),[12,5,5,0,0,0]);assert_eq!(wire(9,2),[u32::MAX;9]);assert_eq!(wire(9,3),[u32::MAX;9]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_RETURN_CALLERS_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.ordinary.records[7].as_mut().unwrap().work[3]=Some([132,136,102,104]);draw(&r,&o);assert_eq!(wire(7,1),[8,32,36,2,4,u32::MAX,10,7*72,74]);o.ordinary.records[7].as_mut().unwrap().work[3]=Some([136,136,102,104]);
 o.ordinary.records[9].as_mut().unwrap().sample_calls.saturated=true;draw(&r,&o);assert_eq!(wire(12,0)[3],u32::MAX);assert_eq!(wire(12,0)[6],u32::MAX);o.ordinary.records[9].as_mut().unwrap().sample_calls.saturated=false;
 o.ordinary=Default::default();o.sites=Default::default();o.ordinary.begin_poll();o.ordinary.copied(ordinary_model::OrdinaryInput{position:0x3ff8,bytes:72,head:None,data:Some((0x80,true))});o.ordinary.tail(0x3ff8,72);o.ordinary.record_return_sample(Some([0x88888888,0xabcdef01]),&mut o.sites);draw(&r,&o);assert_eq!(values(10),[1,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(7,0),[1,0x80,u32::MAX,u32::MAX,u32::MAX,39,u32::MAX,1,0]);assert_eq!(wire(7,1),[1,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,4,0x3ff8,u32::MAX]);assert_eq!(wire(12,0),[1,0x88888888,0xabcdef01,1,1,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(19,3),[u32::MAX;9]);
 if std::env::var_os("SUNFISH_RETURN_CALLERS_DIRTY_SECOND").is_some(){pixels[1080*2340+300*1080+50]^=1;}let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(&sparse[..],&pixels[..]);o.ordinary=Default::default();o.sites=Default::default();draw(&r,&o);assert_eq!(values(2),[0;6]);assert_eq!(wire(7,0),[u32::MAX;9]);assert_eq!(wire(12,0),[u32::MAX;9]);assert_eq!(values(21),[u32::MAX;6]);println!("All32 site rows/five columns, pending/unknown/saturated evidence and both sparse buffers passed");
}
''';p.write_text(s)
   return original(args,*a,**kw)
  source=os.getenv('SUNFISH_RETURN_CALLERS_PANEL_SOURCE',str(ROOT/'rust/src/pixel_mpss_return_callers.rs'))
  with patch.dict(os.environ,SUNFISH_ORDINARY_WORK_PANEL_SOURCE=source),patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_independent_calls_covered_times_and_both_sparse_buffers').test_independent_calls_covered_times_and_both_sparse_buffers()
if __name__=='__main__':unittest.main()
