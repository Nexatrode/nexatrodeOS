"""Physical startup/TFTP projection on the verified peer-skip renderer."""
from pathlib import Path
import json,os,re,shutil,subprocess,unittest
from unittest.mock import patch
import sunfish_peer_snapshot_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
ANCHOR='println!("All32 scoped'
def insert_startup_checks(code,extra):
 assert code.count(ANCHOR)==1,"startup fixture anchor must occur exactly once"
 return code.replace(ANCHOR,extra+ANCHOR)
class Panel(unittest.TestCase):
 def test_fixture_anchor_is_required(self):
  for code in ['fn main(){}',ANCHOR+ANCHOR]:
   with self.assertRaises(AssertionError):insert_startup_checks(code,'checks')
  self.assertEqual(insert_startup_checks('before'+ANCHOR,'checks'),'beforechecks'+ANCHOR)
 def test_retained_startup(self):
  original=subprocess.run
  def compile_child(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text()
    code=code.replace('struct Pair{','struct Pair{queued_at:Option<u64>,newer_published_at:Option<u64>,older_done_at:Option<u64>,').replace('Some(Pair{older_transaction:','Some(Pair{queued_at:Some(180),newer_published_at:Some(210),older_done_at:Some(230),older_transaction:')
    code=code.replace('struct Prior{','struct Prior{publication:Option<Pub>,publication_frozen:bool,').replace('Some(Prior{queued_at:','Some(Prior{publication:None,publication_frozen:false,queued_at:')
    source=Path(os.getenv('SUNFISH_SKIP_STARTUP_VIEW',str(ROOT/'rust/src/pixel_mpss_skip_elf_startup.rs')))
    if source.exists():
     for label in re.findall(r'header_label\(\d+,"([^\"]+)"',source.read_text()):self.assertLessEqual(len(label),40,label)
    defs=('#[path='+json.dumps(str(source.resolve()))+']mod startup_view;\n')if source.exists()else'impl RuntimeDomain{fn show_skip_elf_startup(&self,d:&Display,o:&ModemOwner){self.show_elf_peer_snapshot(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){').replace(' let mut scope=sample_model::',' let startup_trace=o.trace;let startup_old=o.old;\n let mut scope=sample_model::',1)
    extra=r'''
 {o.trace=startup_trace;o.old=startup_old;o.trace.requests=9;o.trace.replies_queued=8;o.trace.queued_names=0x12345678;o.trace.completed_names=0x98765432;o.trace.name_counts=std::array::from_fn(|i|100+i as u32);o.trace.txn4=Some(Txn4{elf_waits:7,received:Some(110),queued:Some(120),published:Some(130),done:Some(140)});let e=o.trace.elf.as_mut().unwrap();e.dispatch.receive_pass_end=Some(210);e.dispatch.registry_entered=Some(220);e.dispatch.selected=Some(230);e.waits_by_reason=[1,2,3,4,5,6];let pair=o.old.target.as_mut().unwrap();pair.older_transaction=3;pair.newer_transaction=4;pair.peer=Address{node:0,port:9};pair.publication_frozen=true;pair.publication=Some(Pub{calls:17,mask:0xaabbccdd,transaction:4,bytes:224,..Default::default()});let p=o.old.predecessor.as_mut().unwrap();p.publication=Some(Pub{calls:41,mask:0x80000005,transaction:3,bytes:224,..Default::default()});p.publication_frozen=true;o.window.as_mut().unwrap().writer.publication=Some(Pub{calls:0x12345678,mask:0xabcdef12,transaction:5,bytes:0xfeff,..Default::default()});
 let h=|tx,at,src,dst,op,aux|RegistryWireHeader{at,tx,command:9,channel:0x8001,parameter:0xf2345678,bytes:0x80,qrtr:Some([1,src,dst]),qmi:None,del_client:None,tftp:Some([op,aux])};let mut rx=rx_model::ElfReceiveWork::default();rx.record(Some(h(false,Some(200),0x89ab0049,0x5000,0x0002ffff,0x01000049)),0xfedcba98,None,false);rx.record(None,8,None,false);o.rx=Some(rx);let mut tx=tx_model::ElfTransmitWork::default();tx.record(Some(h(true,Some(150),0x5002,0x89ab0049,0x0006ffff,0xff001234)),88,None,None);o.tx=Some(tx);
 let startup_draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_skip_elf_startup(&d,o);};startup_draw(&r,&o);
 assert_eq!(wire(5,2),[35,40,45,76,80,96]);assert_eq!(wire(5,3),[3,1,1,41,0x80000005]);assert_eq!(wire(6,2),[10,20,30,40,7]);assert_eq!(wire(6,3),[3,4,0,9,1,1,4]);assert_eq!(wire(7,2),[80,110,130,17,0xaabbccdd]);assert_eq!(wire(7,3),[110,120,130]);assert_eq!(wire(8,2),[1,2,3,4,5,6]);assert_eq!(wire(8,3),[0x12345678,0xabcdef12,5,0xfeff]);assert_eq!(wire(9,2),[9,8,0x12345678,0x98765432]);assert_eq!(wire(9,3),(100..107).collect::<Vec<_>>());assert_eq!(wire(10,2),[1,1,0,0,0]);assert_eq!(wire(12,0),[0,1,100,0xf2345678,0x89ab0049,0x5000,0x0002ffff,0x01000049,0xfedcba98]);assert_eq!(wire(12,1),[1,1,50,0xf2345678,0x5002,0x89ab0049,0x0006ffff,0xff001234,88]);
 let child=pixels.to_vec();r.show_elf_peer_snapshot(&d,&o);for row in(2..=28).filter(|v|!(5..=13).contains(v)){let y=180+row*72;for b in 0..2{assert!(&child[b*n+y*1080..b*n+(y+72)*1080]==&pixels[b*n+y*1080..b*n+(y+72)*1080],"all existing receipt/skip/IO/outcome rows preserved");}}startup_draw(&r,&o);
 for(row,lane)in[(5,2),(5,3),(6,2),(6,3),(7,2),(7,3),(8,2),(8,3),(9,2),(9,3),(10,2),(12,0),(12,1)]{let v=wire(row,lane);let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(row,lane,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert!(before[b]==pixels[b*n+y*1080..b*n+(y+18)*1080],"full32bit startup and raw TFTP pixels");}startup_draw(&r,&o);}
 for field in 0..4{let saved=o.old.target.unwrap();let p=o.old.target.as_mut().unwrap();match field{0=>p.older_transaction=2,1=>p.newer_transaction=5,2=>p.peer.node=9,_=>p.peer.port=8};startup_draw(&r,&o);assert_eq!(wire(6,3)[5],0);assert_eq!(wire(7,2),[u32::MAX;5]);o.old.target=Some(saved);}o.old.predecessor.as_mut().unwrap().publication.as_mut().unwrap().transaction=4;startup_draw(&r,&o);assert_eq!(wire(5,3)[..2],[4,0]);o.old.predecessor.as_mut().unwrap().publication.as_mut().unwrap().transaction=3;
 {let saved=o.old.target.unwrap();let p=o.old.target.as_mut().unwrap();p.publication=None;p.publication_frozen=false;p.newer_published_at=None;startup_draw(&r,&o);assert_eq!(wire(6,3),[3,4,0,9,0,1,u32::MAX]);assert_eq!(wire(7,2),[80,u32::MAX,130,u32::MAX,u32::MAX],"pending pair retains known queue time without publication metadata");o.old.target=Some(saved);}
 o.tx.as_mut().unwrap().records[0].as_mut().unwrap().header.as_mut().unwrap().at=Some(200);startup_draw(&r,&o);assert_eq!(wire(12,0)[2],100);assert_eq!(wire(12,1)[2],100,"shared sample-start tag may repeat");o.tx.as_mut().unwrap().records[0].as_mut().unwrap().header.as_mut().unwrap().at=Some(150);startup_draw(&r,&o);
 for(row,label)in[(10,"POST PUB TFTP RX TX RXOM TXOM VIEWOM"),(11,"D ORD SAMPLESTART_US I SRC DST OP AUX N")]{let y=180+row*72;let before=[pixels[y*1080..(y+24)*1080].to_vec(),pixels[n+y*1080..n+(y+24)*1080].to_vec()];d.real.header_label(row,label);for b in 0..2{assert!(before[b]==pixels[b*n+y*1080..b*n+(y+24)*1080],"postpublication sample-start scope labels must be visible");}startup_draw(&r,&o);}
 o.old.target.as_mut().unwrap().peer.node=9;startup_draw(&r,&o);assert_eq!(wire(6,3),[3,4,9,9,1,0,4]);assert_eq!(wire(7,2),[u32::MAX;5]);assert_eq!(wire(6,2),[10,20,30,40,7]);o.old.target.as_mut().unwrap().peer.node=0;o.old.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=3;startup_draw(&r,&o);assert_eq!(wire(6,3)[5],0);assert_eq!(wire(7,2),[u32::MAX;5]);
 r.hz=0;startup_draw(&r,&o);assert_eq!(wire(12,0)[2],u32::MAX);assert_eq!(wire(12,0)[4],0x89ab0049);r.hz=1000000;
 let mut rx=rx_model::ElfReceiveWork::default();for i in 0..40{rx.record(Some(h(false,Some(101+i),i as u32,0x5000,0x00040001,4)),8,None,false);}o.rx=Some(rx);let mut tx=tx_model::ElfTransmitWork::default();for i in 0..20{tx.record(Some(h(true,None,0x5000,i,0x00050001,19)),8,None,None);}o.tx=Some(tx);startup_draw(&r,&o);assert_eq!(wire(10,2),[24,8,16,12,24]);for i in 0..8{assert_eq!(wire(12+i/4,i%4)[1],if i<4{i as u32+1}else{i as u32+17});}o.rx=None;startup_draw(&r,&o);assert_eq!(wire(10,2),[u32::MAX,8,u32::MAX,12,u32::MAX]);assert_eq!(wire(12,0)[0],1);assert_eq!(wire(12,0)[2],u32::MAX);
 o.rx=None;o.tx=None;o.trace.elf=None;o.trace.txn4=None;o.old.predecessor=None;o.old.target=None;o.window=None;startup_draw(&r,&o);assert_eq!(wire(5,2),[u32::MAX;6]);assert_eq!(wire(6,2),[u32::MAX;5]);assert_eq!(wire(6,3),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0,u32::MAX]);assert_eq!(wire(7,2),[u32::MAX;5]);assert_eq!(wire(7,3),[u32::MAX;3]);assert_eq!(wire(8,2),[u32::MAX;6]);assert_eq!(wire(8,3),[u32::MAX;4]);assert_eq!(wire(10,2),[u32::MAX;5]);let clean=pixels.to_vec();pixels.fill(0);startup_draw(&r,&o);assert!(clean==pixels,"no stale startup/TFTP rows after missing/reset data");assert!(&pixels[..n]==&pixels[n..]);}
'''
    code=insert_startup_checks(code,extra);path.write_text(code)
    if capture:=os.getenv('SUNFISH_SKIP_STARTUP_CAPTURE'):
     d=Path(capture);d.mkdir(parents=True,exist_ok=True);shutil.copy2(path,d/'panel.rs');args=list(args)+['--emit',f'link,dep-info={d/"panel.d"}']
   z=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_SKIP_STARTUP_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_SKIP_STARTUP_CAPTURE'])/'panel')
   return z
  with patch.object(base.subprocess,'run',side_effect=compile_child):base.Panel('test_peer_snapshot_outcomes').test_peer_snapshot_outcomes()
if __name__=='__main__':unittest.main()
