"""Compile the actual selected native view and check both physical buffers."""
from pathlib import Path
import os,hashlib,json,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_tx4_veto_fallback_panel_test as parent
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_actual_return_burst(self):
  captured={}
  def capture(args,*a,**kw):
   if args[0]=='rustc':captured['args']=args;captured['code']=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text();raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(parent.subprocess,'run',side_effect=capture):parent.Panel('test_actual_fallback_projection').test_actual_fallback_projection()
  except Stop:pass
  code=captured['code'].split(' o.old.target.as_mut().unwrap().peer=')[0]
  code=code.replace('struct Pair{','struct Pair{return_burst:Burst,').replace('Pair{ack_followup:','Pair{return_burst:Burst::default(),ack_followup:')
  defs="#[derive(Clone,Copy,Default)]struct Burst{started:bool,finished:bool,returned:u32,attempts:u8,commits:u8,results:u32,end_reason:u8,published:Option<bool>,rx:Option<(u32,u32)>,before:Option<u32>,after:Option<u32>}\n"
  code=code.replace('fn main(){',defs+'fn main(){')+r'''
 o.old.target.as_mut().unwrap().peer=Address{node:0,port:9};o.work.as_mut().unwrap().peer=Address{node:0,port:9};
 o.old.target.as_mut().unwrap().return_burst=Burst{started:true,finished:true,returned:0xf1234567,attempts:4,commits:4,results:0x05050505,end_reason:1,published:Some(true),rx:Some((0,0)),before:Some(0x80000000),after:Some(0x80000004)};
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected(&d,o);assert!(d.titles.borrow().iter().any(|(n,t)|*n==1&&t=="TX4 RETURN BURST"));};let wire=|n,l|d.wires.borrow().iter().find(|r|r.0==n&&r.1==l).unwrap().2.clone();draw(&r,&o);
 assert!(!d.rows.borrow().iter().any(|r|r.0==13),"row13 large values overlap lanes2/3");assert_eq!(wire(13,2),[0xf1234567,4,4,0x05050505,1,0]);assert_eq!(wire(13,3),[0x10001,0x80000000,0x80000004,1,0,4]);assert_eq!(wire(24,3).len(),10);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_RETURN_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.old.target.as_mut().unwrap().return_burst=Burst{started:true,returned:0x20,attempts:1,..Default::default()};draw(&r,&o);assert_eq!(wire(13,2),[0x20,1,0,0,u32::MAX,u32::MAX]);assert_eq!(wire(13,3),[0x10000,u32::MAX,u32::MAX,0,u32::MAX,4]);r.hz=0;draw(&r,&o);assert_eq!(wire(13,2)[0],0x20);o.old.target.as_mut().unwrap().newer_transaction=5;draw(&r,&o);assert_eq!(wire(13,2),[u32::MAX;6]);assert_eq!(wire(13,3),[u32::MAX;6]);o.old.target=None;draw(&r,&o);assert_eq!(wire(13,2),[u32::MAX;6]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Bounded return group, full widths/unknown/foreign/clockless, both buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_RETURN_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code)
   args=captured['args'];src=next(i for i,x in enumerate(args)if str(x).endswith('/panel.rs'));args[src]=str(p/'panel.rs');args[args.index('-o')+1]=str(p/'panel');args[args.index('--emit')+1]=f'link,dep-info={p/"panel.d"}';args+=['--cfg','feature="sunfish-tx4-return-burst"']
   subprocess.run(args,check=True);(p/'compiled-source.json').write_text(json.dumps({'sha256':hashlib.sha256((p/'panel.rs').read_bytes()).hexdigest(),'compiler_args':args},indent=2)+'\n');subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
