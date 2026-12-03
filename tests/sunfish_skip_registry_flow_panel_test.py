"""All retained pre-ELF registry headers on actual two-framebuffer pixels."""
from pathlib import Path
import json,os,re,shutil,subprocess,unittest
from unittest.mock import patch
import sunfish_skip_elf_startup_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_registry_flow(self):
  original=subprocess.run
  def compile_child(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text();source=Path(os.getenv('SUNFISH_REGISTRY_FLOW_VIEW',str(ROOT/'rust/src/pixel_mpss_skip_registry_flow.rs')))
    code=code.replace('struct ModemOwner{','#[derive(Clone,Copy)]struct WireLog{headers:[Option<RegistryWireHeader>;79],completion:Option<RegistryWireHeader>,omitted:u32,unparsed:u32,finished:bool}\nstruct ModemOwner{wire_log:Option<WireLog>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{wire_log:None,').replace('impl ModemOwner{','impl ModemOwner{fn registry_wire_headers(&self)->Option<WireLog>{self.wire_log}')
    defs=('#[path='+json.dumps(str(source.resolve()))+']mod registry_flow_view;\n')if source.exists()else'impl RuntimeDomain{fn show_skip_registry_flow(&self,d:&Display,_:&ModemOwner){for row in 2..=28{d.replace_line(row,"");}}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    if source.exists():
     for label in re.findall(r'header_label\(\d+,"([^\"]+)"',source.read_text()):self.assertLessEqual(len(label),40,label)
    extra=r'''
 {o.trace=startup_trace;o.old=startup_old;o.fifo=Some(Fifo{peer_tail_at:Some(145),completion:Some(RxDone{visible_at_close:None,last_absent:Some(175),first_visible:Some(176),bytes_ahead:Some(96)}),finished:true,history_evictions:3});o.old.predecessor.as_mut().unwrap().publication=Some(Pub{transaction:3,calls:2,mask:5,..Default::default()});o.old.predecessor.as_mut().unwrap().publication_frozen=true;
 let header=RegistryWireHeader{at:Some(200),tx:false,command:9,channel:0x8123,parameter:0xf2345678,bytes:0x1234,qrtr:Some([0x80000001,0x89ab0049,0xfedc5000]),qmi:None,del_client:None,tftp:Some([0x0001ffff,0x02000049])};let mut log=WireLog{headers:[None;79],completion:Some(RegistryWireHeader{at:None,tx:true,command:14,..header}),omitted:0xabcdef12,unparsed:0x12345678,finished:true};for i in 0..79{log.headers[i]=Some(RegistryWireHeader{parameter:i as u32,..header});}log.headers[0]=Some(header);log.headers[1]=Some(RegistryWireHeader{tx:true,qmi:Some((2,0xabcd,0xfedc)),tftp:None,..header});log.headers[2]=Some(RegistryWireHeader{del_client:Some([0x80000000,0x89abcdef]),..header});log.headers[3]=Some(RegistryWireHeader{qmi:None,tftp:None,del_client:None,qrtr:None,..header});o.wire_log=Some(log);
 let flow_draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_skip_registry_flow(&d,o);};flow_draw(&r,&o);
 assert_eq!(wire(2,2),[0,1,0xabcdef12,0x12345678,79,77,0],"registry capture counters and all79 slots");assert_eq!(wire(3,2),[35,40,45,76,80,96,3]);assert_eq!(wire(3,3),[75,1]);
 assert_eq!(wire(8,0),[100,0,0x81230009,0xf2345678,0x1234,0x80000001,0x89ab0049,0xfedc5000,2,0x0001ffff,0x02000049],"raw TFTP full32bit fields");assert_eq!(wire(8,1)[8..],[1,2,0xabcdfedc]);assert_eq!(wire(8,2)[6..],[0x80000000,0x89abcdef,3,u32::MAX,u32::MAX],"close wins conflicting scalar metadata");assert_eq!(wire(8,3)[5..],[u32::MAX,u32::MAX,u32::MAX,0,u32::MAX,u32::MAX]);assert_eq!(wire(27,2)[3],78);assert_eq!(wire(27,3),[u32::MAX,1,0x8123000e,0xf2345678,0x1234,0x80000001,0x89ab0049,0xfedc5000,2,0x0001ffff,0x02000049],"separate exact completion stays slot79");
 for(row,lane)in[(2,2),(3,2),(8,0),(8,1),(8,2),(8,3),(27,2),(27,3)]{let v=wire(row,lane);let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];let widths:Vec<usize>=if row>=8&&row<=27{vec![8,1,8,8,4,8,8,8,1,8,8]}else{vec![8;v.len()]};d.real.wire_row(row,lane,&v.iter().zip(widths).map(|(v,w)|(*v,w)).collect::<Vec<_>>());for b in 0..2{assert!(before[b]==pixels[b*n+y*1080..b*n+(y+18)*1080],"registry flow physical full-width pixels");}flow_draw(&r,&o);}
 {let p=o.old.target.as_mut().unwrap();p.older_transaction=3;p.newer_transaction=4;p.peer=Address{node:0,port:9};p.queued_at=Some(180);p.newer_published_at=Some(210);p.older_done_at=Some(230);p.publication=Some(Pub{transaction:4,calls:17,mask:5,..Default::default()});}flow_draw(&r,&o);assert_eq!(wire(5,2),[80,110,130,17,5]);o.old.target.as_mut().unwrap().peer.node=1;flow_draw(&r,&o);assert_eq!(wire(4,3)[5],0);assert_eq!(wire(5,2),[u32::MAX;5],"wrong peer invalidates pair clocks");o.old.target.as_mut().unwrap().peer.node=0;o.old.target.as_mut().unwrap().publication=None;o.old.target.as_mut().unwrap().newer_published_at=None;flow_draw(&r,&o);assert_eq!(wire(5,2),[80,u32::MAX,130,u32::MAX,u32::MAX],"pending pair preserves queue time");
 o.wire_log.as_mut().unwrap().headers[0]=None;flow_draw(&r,&o);assert!(!d.wires.borrow().iter().any(|(r,l,_)|(*r,*l)==(8,0)),"storage hole clears its own lane");assert_eq!(wire(8,1)[1],1);r.hz=0;flow_draw(&r,&o);assert_eq!(wire(8,1)[0],u32::MAX);r.hz=1000000;
 o.wire_log=Some(WireLog{headers:[None;79],completion:None,omitted:0,unparsed:0,finished:false});flow_draw(&r,&o);assert_eq!(wire(2,2),[0;7]);assert!(!d.wires.borrow().iter().any(|(r,l,_)|(*r,*l)==(27,3)));o.wire_log=None;flow_draw(&r,&o);assert_eq!(wire(2,2),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);let old=pixels.to_vec();pixels.fill(0);flow_draw(&r,&o);assert!(old==pixels,"all missing trace data clears stale pixels");assert!(&pixels[..n]==&pixels[n..]);}
'''
    code=base.insert_startup_checks(code,extra);path.write_text(code)
    if capture:=os.getenv('SUNFISH_REGISTRY_FLOW_CAPTURE'):
     d=Path(capture);d.mkdir(parents=True,exist_ok=True);shutil.copy2(path,d/'panel.rs');args=list(args)+['--emit',f'link,dep-info={d/"panel.d"}']
   z=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_REGISTRY_FLOW_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_REGISTRY_FLOW_CAPTURE'])/'panel')
   return z
  with patch.object(base.subprocess,'run',side_effect=compile_child):base.Panel('test_retained_startup').test_retained_startup()
if __name__=='__main__':unittest.main()
