"""Actual selected view: full credit identity, explicit unknowns and both framebuffers."""
from pathlib import Path
import os,hashlib,json,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_tx4_post_burst_gates_panel_test as parent
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_credit_predecessors(self):
  captured={}
  def capture(args,*a,**kw):
   if args[0]=='rustc':captured['args']=args;captured['code']=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text();raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(parent.subprocess,'run',side_effect=capture):parent.Panel('test_actual_return_burst').test_actual_return_burst()
  except Stop:pass
  code=captured['code'].split(' o.old.target.as_mut().unwrap().peer=')[0]
  code=code.replace('struct PostState{','struct PostState{credit:Option<CreditCandidate>,').replace('struct PostRecord{','struct PostRecord{wire_qrtr:Option<[u32;3]>,')
  code=code.replace('fn main(){','#[derive(Clone,Copy)]struct CreditCandidate{slot:u32,ready_count:u32,source:Address,destination:Address,len:u32,sent:u32,remote:u32}\nfn main(){')+r'''
 o.old.target.as_mut().unwrap().peer=Address{node:0,port:9};o.work.as_mut().unwrap().peer=Address{node:0,port:9};
 for i in 0..8{o.work.as_mut().unwrap().post_burst.records[i]=Some(PostRecord{before:Some(0x80000000+i as u32),state:Some(PostState{flags:0x0011c19f,credit:Some(CreditCandidate{slot:i as u32,ready_count:8,source:Address{node:0x1234,port:0xf1234567+i as u32},destination:Address{node:0xabcd,port:0x87654321},len:0xabcd,sent:0x1234,remote:0xfedcba98}),..Default::default()}),result:5,header:Some(FHeader{at:Some(150+i as u64),command:9,parameter:0x12345678}),wire_qrtr:Some([7,0x99999999,0x88888888]),published_after:Some(i==7),..Default::default()});}
 o.work.as_mut().unwrap().post_burst.calls=12;o.work.as_mut().unwrap().post_burst.omitted=4;o.work.as_mut().unwrap().post_burst.finished=true;
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected(&d,o);assert!(d.titles.borrow().iter().any(|(n,t)|*n==1&&t=="TX4 CREDIT PREDECESSORS"));};let wire=|n,l|d.wires.borrow().iter().find(|r|r.0==n&&r.1==l).unwrap().2.clone();let positions=[(8,2),(8,3),(9,0),(9,1),(9,2),(9,3),(10,2),(10,3)];draw(&r,&o);
 assert_eq!(&values(7)[..4],&[12,4,0,1]);assert_eq!(wire(5,2),[0x1234abcd;8]);
 for(i,(n,l))in positions.into_iter().enumerate(){assert_eq!(wire(n,l),[50+i as u32,0x80000000+i as u32,0x0551c19f|if i==7{1<<23}else{0},0x80000+i as u32,0xf1234567+i as u32,0x87654321,0xfedcba98,0xabcd,0x1234,0x90007]);}assert_eq!(wire(24,3).len(),10);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_CREDIT_PREDECESSORS_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.work.as_mut().unwrap().post_burst.records[0]=Some(PostRecord{before:Some(0),state:Some(PostState::default()),result:6,..Default::default()});o.work.as_mut().unwrap().post_burst.records[1]=None;draw(&r,&o);assert_eq!(wire(8,2),[u32::MAX,0,0x06000000,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0xffff,0xffff,u32::MAX]);assert_eq!(wire(8,3),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0xffff,0xffff,u32::MAX]);assert_eq!(wire(5,2)[0],u32::MAX);
 let r0=o.work.as_mut().unwrap().post_burst.records[2].as_mut().unwrap();r0.state.as_mut().unwrap().credit.as_mut().unwrap().source.node=0x12345678;r0.state.as_mut().unwrap().credit.as_mut().unwrap().len=0x12345678;r0.state.as_mut().unwrap().credit.as_mut().unwrap().sent=0x98765432;r0.state.as_mut().unwrap().credit.as_mut().unwrap().slot=0x12345678;r0.wire_qrtr=Some([0x12345678,0,0]);draw(&r,&o);assert_eq!(wire(5,2)[2],u32::MAX);assert_eq!(wire(9,0)[3],u32::MAX);assert_eq!(&wire(9,0)[7..],[0xffff,0xffff,u32::MAX]);
 r.hz=0;draw(&r,&o);assert_eq!(wire(9,1)[0],u32::MAX);assert_eq!(wire(9,1)[4],0xf123456a);o.old.target.as_mut().unwrap().newer_transaction=5;draw(&r,&o);for(n,l)in positions{assert_eq!(wire(n,l),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0xffff,0xffff,u32::MAX]);}assert_eq!(wire(5,2),[u32::MAX;8]);o.old.target=None;draw(&r,&o);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Credit flow metadata, full-width ports/remotes, packed overflow, unknowns and both buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_CREDIT_PREDECESSORS_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code)
   args=captured['args'];src=next(i for i,x in enumerate(args)if str(x).endswith('/panel.rs'));args[src]=str(p/'panel.rs');args[args.index('-o')+1]=str(p/'panel');args[args.index('--emit')+1]=f'link,dep-info={p/"panel.d"}';args+=['--cfg','feature="sunfish-tx4-credit-predecessors"','--cfg','feature="sunfish-tx4-post-burst-gates"']
   subprocess.run(args,check=True);(p/'compiled-source.json').write_text(json.dumps({'sha256':hashlib.sha256((p/'panel.rs').read_bytes()).hexdigest(),'compiler_args':args},indent=2)+'\n');subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
