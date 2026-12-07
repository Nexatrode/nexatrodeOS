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
  code=code.replace('struct Pair{','struct Pair{ordinary_credit:OrdinaryCredit,').replace('Pair{return_burst:','Pair{ordinary_credit:OrdinaryCredit::default(),return_burst:').replace('Pair{queued_at:','Pair{ordinary_credit:OrdinaryCredit::default(),queued_at:').replace('Pair{publication:','Pair{ordinary_credit:OrdinaryCredit::default(),publication:')
  code=code.replace('fn main(){',"#[derive(Default,Clone,Copy)]struct OrdinaryCredit{armed:bool,attempts:u32,result:u8,slot:u32,remote:u32,source:u32,destination:u32}\n#[derive(Clone,Copy)]struct CreditCandidate{slot:u32,ready_count:u32,source:Address,destination:Address,len:u32,sent:u32,remote:u32}\nfn main(){")+r'''
 o.old.target.as_mut().unwrap().peer=Address{node:0,port:9};o.work.as_mut().unwrap().peer=Address{node:0,port:9};
 o.old.target.as_mut().unwrap().ordinary_credit=OrdinaryCredit{armed:true,attempts:1,result:2,slot:7,remote:0xfedcba98,source:0xf1234567,destination:0x87654321};
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected(&d,o);assert!(d.titles.borrow().iter().any(|(n,t)|*n==1&&t=="TX4 ORDINARY CREDIT TURN"));};let wire=|n,l|d.wires.borrow().iter().find(|r|r.0==n&&r.1==l).unwrap().2.clone();draw(&r,&o);assert_eq!(values(5),[1,1,2,7,0xfedcba98]);assert_eq!(wire(5,3),[0xf1234567,0x87654321]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ORDINARY_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.old.target.as_mut().unwrap().newer_transaction=5;draw(&r,&o);assert_eq!(values(5),[u32::MAX;5]);assert_eq!(wire(5,3),[u32::MAX;2]);o.old.target=None;draw(&r,&o);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Actual bounded credit selection, full width identity, unknown and both buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_ORDINARY_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code)
   args=captured['args'];src=next(i for i,x in enumerate(args)if str(x).endswith('/panel.rs'));args[src]=str(p/'panel.rs');args[args.index('-o')+1]=str(p/'panel');args[args.index('--emit')+1]=f'link,dep-info={p/"panel.d"}';args+=['--cfg','feature="sunfish-tx4-ordinary-credit-turn"','--cfg','feature="sunfish-tx4-credit-predecessors"','--cfg','feature="sunfish-tx4-post-burst-gates"']
   subprocess.run(args,check=True);(p/'compiled-source.json').write_text(json.dumps({'sha256':hashlib.sha256((p/'panel.rs').read_bytes()).hexdigest(),'compiler_args':args},indent=2)+'\n');subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
