"""Compile the actual selected native view and check both physical buffers."""
from pathlib import Path
import os,hashlib,json,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_tx4_return_burst_panel_test as parent
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_actual_return_burst(self):
  captured={}
  def capture(args,*a,**kw):
   if args[0]=='rustc':captured['args']=args;captured['code']=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text();raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(parent.subprocess,'run',side_effect=capture):parent.Panel('test_actual_return_burst').test_actual_return_burst()
  except Stop:pass
  code=captured['code'].split(' o.old.target.as_mut().unwrap().peer=')[0]
  code=code.replace('struct Work{','struct Work{post_burst:PostTrace,').replace('let mut work=Work{','let mut work=Work{post_burst:PostTrace::default(),')
  defs="""
#[derive(Clone,Copy,Default)]struct PostState{flags:u32,backing:Option<u32>,requested:u32,fitting:Option<u32>}
#[derive(Clone,Copy,Default)]struct PostRecord{before:Option<u32>,after:Option<u32>,state:Option<PostState>,guarded:bool,followup:Option<u8>,priority:Option<u8>,grant:Option<u8>,result:u8,header:Option<FHeader>,published_after:Option<bool>,rx:Option<(u32,u32)>}
#[derive(Clone,Copy,Default)]struct PostTrace{calls:u32,omitted:u32,active:bool,finished:bool,records:[Option<PostRecord>;8]}
"""
  code=code.replace('fn main(){',defs+'fn main(){')+r'''
 o.old.target.as_mut().unwrap().peer=Address{node:0,port:9};o.work.as_mut().unwrap().peer=Address{node:0,port:9};
 for i in 0..8{o.work.as_mut().unwrap().post_burst.records[i]=Some(PostRecord{before:Some(0x80000000+i as u32),after:Some(0x80000001+i as u32),state:Some(PostState{flags:0x0011c19f,backing:Some(0xf1234567+i as u32),requested:0xfedcba98,fitting:Some(0x87654321)}),guarded:i==1,followup:if i==2{Some(7)}else{None},priority:Some(2),grant:Some(3),result:5,header:Some(FHeader{at:Some(150+i as u64),command:0x1234,parameter:0xfabcdef0+i as u32}),published_after:Some(i==7),rx:Some((0x87654321,if i==3{1}else{0}))});}
 o.work.as_mut().unwrap().post_burst.calls=12;o.work.as_mut().unwrap().post_burst.omitted=4;o.work.as_mut().unwrap().post_burst.finished=true;
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected(&d,o);assert!(d.titles.borrow().iter().any(|(n,t)|*n==1&&t=="TX4 POST BURST GATES"));};let wire=|n,l|d.wires.borrow().iter().find(|r|r.0==n&&r.1==l).unwrap().2.clone();let positions=[(8,2),(8,3),(9,0),(9,1),(9,2),(9,3),(10,2),(10,3)];draw(&r,&o);
 assert!(!d.rows.borrow().iter().any(|r|r.0==5||r.0==10));assert_eq!(&values(7)[..4],&[12,4,0,1]);assert_eq!(wire(5,2),[0,1,9,0,0,0,0,0]);
 for(i,(n,l))in positions.into_iter().enumerate(){let flags=0x0551c19f|if i==7{1<<23}else{0}|if i==1{1<<17}else{0}|if i==3{1<<21}else{0};assert_eq!(wire(n,l),[50+i as u32,0x80000000+i as u32,flags,0xf1234567+i as u32,0xfedcba98,0x87654321,0x203,0x1234,0xfabcdef0+i as u32,0x87654321]);}assert_eq!(wire(24,3).len(),10);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_POST_GATES_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.work.as_mut().unwrap().post_burst.records[0]=Some(PostRecord{before:Some(0),state:Some(PostState::default()),result:6,..Default::default()});o.work.as_mut().unwrap().post_burst.records[1]=None;draw(&r,&o);assert_eq!(wire(8,2),[u32::MAX,0,0x06000000,u32::MAX,0,u32::MAX,0xffff,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(8,3),[u32::MAX;10]);
 r.hz=0;draw(&r,&o);assert_eq!(wire(9,0)[0],u32::MAX);assert_eq!(wire(9,0)[8],0xfabcdef2);o.old.target.as_mut().unwrap().newer_transaction=5;draw(&r,&o);for(n,l)in positions{assert_eq!(wire(n,l),[u32::MAX;10]);}assert_eq!(wire(5,2),[u32::MAX;8]);o.old.target=None;draw(&r,&o);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Post-burst ten columns, path/gates/backing sources, unknown/error/foreign/clockless and both buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_POST_GATES_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code)
   args=captured['args'];src=next(i for i,x in enumerate(args)if str(x).endswith('/panel.rs'));args[src]=str(p/'panel.rs');args[args.index('-o')+1]=str(p/'panel');args[args.index('--emit')+1]=f'link,dep-info={p/"panel.d"}';args+=['--cfg','feature="sunfish-tx4-post-burst-gates"']
   subprocess.run(args,check=True);(p/'compiled-source.json').write_text(json.dumps({'sha256':hashlib.sha256((p/'panel.rs').read_bytes()).hexdigest(),'compiler_args':args},indent=2)+'\n');subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
