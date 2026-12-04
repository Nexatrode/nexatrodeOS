"""Actual renderer: current eight-slot capture cannot collide with lower outcomes."""
from pathlib import Path
from unittest.mock import patch
import os,subprocess,unittest
import sunfish_ready_startup_outcome_test as base
from sunfish_panel_compile_capture import capture_final
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_fast_outcome_with_current_eight_slot_capture(self):
  original=subprocess.run
  def compile_final(args,*a,**kw):
   if args[0]=='rustc':
    args=list(args);source=next(Path(q)for q in args if str(q).endswith('/panel.rs'));code=source.read_text()
    view=Path(os.getenv('SUNFISH_FAST_VIEW',str(ROOT/'rust/src/pixel_mpss_fast_startup_outcome.rs'))).resolve()
    code=code.replace(str(ROOT/'rust/src/pixel_mpss_ready_startup_outcome.rs'),str(view)).replace('show_ready_startup_outcome','show_fast_startup_outcome').replace('READY STARTUP OUTCOME','FAST STARTUP OUTCOME')
    code=code.replace('struct Address{port:u32}','struct Address{node:u32,port:u32}').replace('Address{port:','Address{node:0,port:')
    code=code.replace('struct Publication{calls:u32','struct Publication{transaction:u16,calls:u32').replace('Publication{calls:3','Publication{transaction:3,calls:3').replace('Publication{calls:4','Publication{transaction:4,calls:4')
    code=code.replace('target:Option<Prior>','target:Option<Pair>').replace('struct Window{','struct Window{')
    code=code.replace('Some(Prior{publication:Some(Publication{transaction:4','Some(Pair{older_transaction:3,newer_transaction:4,peer:Address{node:0,port:9},publication:Some(Publication{transaction:4').replace('..Prior::default()','..Pair::default()')
    pair='#[derive(Clone,Copy,Default)]struct Pair{older_transaction:u16,newer_transaction:u16,peer:Address,publication:Option<Publication>,publication_frozen:bool}\n'
    code=code.replace('#[derive(Clone,Copy,Default)]struct Window{',pair+'#[derive(Clone,Copy,Default)]struct Window{')
    code=code.replace('reads:[Option<Read>;4]','reads:[Option<Read>;8]').replace('for i in 0..4{o.early.reads','for i in 0..8{o.early.reads')
    code=code.replace('o.early.total=[3,4];','o.early.reads[3].as_mut().unwrap().peer.port=0xfedcba98;o.early.reads[3].as_mut().unwrap().client=0xdeadbeef;\n o.early.total=[3,4];')
    code=code.replace('assert!(second&&n<29);','assert!(second&&n<29);assert!(v.iter().all(|(_,width)|*width==8),"all outcome words retain full32bit widths");')
    code=code.replace('assert_eq!(values(7),[0;5]);','assert_eq!(values(7),[10,10,10,10,80,0]);').replace('assert_eq!(values(7),[31,2,1,1,1]);','assert_eq!(values(7),[10,10,10,10,80,0]);')
    anchor=' for(name,kind)in['
    extra='''
 assert_eq!(values(20),[2,0xfedcba98,0xbf,5,1,0xdeadbeef]);
 let saved=o.window.target;
 for which in 0..5{let target=o.window.target.as_mut().unwrap();match which{0=>target.older_transaction=2,1=>target.newer_transaction=5,2=>target.peer.node=1,3=>target.peer.port=10,_=>target.publication.as_mut().unwrap().transaction=5};d.rows.borrow_mut().clear();r.show_fast_startup_outcome(&d,&o);assert_eq!(&values(6)[3..],&[0,u32::MAX,u32::MAX],"foreign pair/publication cannot be attributed to TX4");assert_eq!(values(7)[5],u32::MAX);o.window.target=saved;}
 o.window.target.as_mut().unwrap().publication.as_mut().unwrap().mask|=1<<23;d.rows.borrow_mut().clear();r.show_fast_startup_outcome(&d,&o);assert_eq!(values(7)[5],1,"ACK marker is attempt only");o.window.target=saved;
 o.window.predecessor.as_mut().unwrap().publication.as_mut().unwrap().transaction=2;d.rows.borrow_mut().clear();r.show_fast_startup_outcome(&d,&o);assert_eq!(values(3),[u32::MAX;3],"foreign predecessor metadata stays unknown");o.window.predecessor.as_mut().unwrap().publication.as_mut().unwrap().transaction=3;
'''
    assert anchor in code;code=code.replace(anchor,extra+anchor)
    code=code.replace('assert_eq!(values(3),[u32::MAX;3]);assert_eq!(&values(21)', 'assert_eq!(values(3),[u32::MAX;3]);assert_eq!(values(7),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0]);assert_eq!(&values(21)')
    code=code.replace('assert_eq!(values(5),[u32::MAX;4]);','assert_eq!(values(5),[u32::MAX;4]);assert_eq!(values(7),[u32::MAX;6]);assert_eq!(values(8),[u32::MAX;6]);')
    code=code.replace(' println!("Actual outcome renderer passed:', ' let before=pixels.clone();pixels.fill(0);d.rows.borrow_mut().clear();r.show_fast_startup_outcome(&d,&o);assert_eq!(before,pixels,"missing evidence clears previous pixels");\n println!("Actual fast outcome renderer passed:')
    # Distinct intervals catch swapped clock endpoints, not just row placement.
    for old,new in [
     ('queued:Some(210),published:Some(220),done:Some(230)','queued:Some(211),published:Some(240),done:Some(280)'),
     ('queued:Some(310),published:Some(320),done:Some(330)','queued:Some(317),published:Some(340),done:Some(371)'),
     ('assert_eq!(values(4),[100,110,120,130]);','assert_eq!(values(4),[100,111,140,180]);'),
     ('assert_eq!(values(5),[200,210,220,230]);','assert_eq!(values(5),[200,217,240,271]);'),
     ('[10,10,10,10,80,0]','[17,23,31,29,60,0]')]:
     assert old in code,old
     code=code.replace(old,new)
    independence=r'''
 // A prior MCFG observation cannot fabricate a post-completion request.
 let saved_post=o.trace.elf_exchange.unwrap().first_tftp_request;
 let saved_cap=o.cap;
 {let m=o.cap.as_mut().unwrap().mcfg.as_mut().unwrap();m.received=Some(330);m.queued=Some(340);}
 o.trace.elf_exchange.as_mut().unwrap().first_tftp_request=None;
 d.rows.borrow_mut().clear();r.show_fast_startup_outcome(&d,&o);
 assert_eq!(values(9),[1;5]);
 assert_eq!(values(22),[u32::MAX;4],"no accepted post-ELF request is unknown even with a real MCFG watch");
 assert_eq!(values(23),[0x4a,0x18f,42,1,6,u32::MAX]);
 assert_eq!(values(24),[230,240,u32::MAX,u32::MAX,420,430]);
 // Conversely, a present post request does not manufacture an MCFG watch.
 o.trace.elf_exchange.as_mut().unwrap().first_tftp_request=saved_post;o.cap=None;
 d.rows.borrow_mut().clear();r.show_fast_startup_outcome(&d,&o);
 assert_eq!(values(22),[7,1,0x4a,73]);
 assert_eq!(values(23),[u32::MAX,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);
 assert_eq!(values(24),[u32::MAX;6]);assert_eq!(values(25),[u32::MAX;5]);o.cap=saved_cap;
'''
    assert code.count(' r.hz=0;')==1
    code=code.replace(' r.hz=0;',independence+' r.hz=0;')
    p=Path(os.getenv('SUNFISH_BURST_CAPTURE',str(source.parent))).resolve();p.mkdir(parents=True,exist_ok=True);final=p/'panel.rs';final.write_text(code)
    args=[str(final)if str(q)==str(source)else q for q in args];out=args.index('-o')+1;args[out]=str(p/'panel');args+=['--emit',f'link,dep-info={p/"panel.d"}'];capture_final(args)
    return original(args,*a,**kw)
   if len(args)==1 and Path(str(args[0])).name=='panel':
    p=Path(os.getenv('SUNFISH_BURST_CAPTURE',str(Path(str(args[0])).parent))).resolve();args=[str(p/'panel')]
   return original(args,*a,**kw)
  with patch.object(base.subprocess,'run',side_effect=compile_final):base.Outcome('test_physical_outcome_renderer').test_physical_outcome_renderer()
if __name__=='__main__':unittest.main()
