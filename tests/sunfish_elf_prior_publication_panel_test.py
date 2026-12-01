"""Real focused renderer against the existing two-framebuffer native fixture."""
from pathlib import Path
import json,os,shutil,subprocess,unittest,re
from unittest.mock import patch
import sunfish_elf_own_state_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_exact_prior_publication_projection(self):
  original=subprocess.run
  def compile_view(args,*a,**kw):
   if args[0]=='rustc':
    path=next(Path(x)for x in args if str(x).endswith('/panel.rs'));code=path.read_text().split(' let draw=',1)[0]
    code=code.replace('struct Pair{','struct Pair{queued_at:Option<u64>,newer_published_at:Option<u64>,older_done_at:Option<u64>,').replace('Some(Pair{older_transaction:','Some(Pair{queued_at:Some(180),newer_published_at:Some(210),older_done_at:Some(230),older_transaction:')
    code=code.replace('struct Prior{','struct Prior{publication:Option<Pub>,publication_frozen:bool,grant:Option<PriorGrant>,').replace('Some(Prior{queued_at:','Some(Prior{publication:None,publication_frozen:false,grant:None,queued_at:')
    defs='#[derive(Clone,Copy)]struct PriorGrant{intent:u32,converted_at:Option<u64>,advertised_at:Option<u64>,ack_at:Option<u64>}\n'
    source=Path(os.getenv('SUNFISH_ELF_PRIOR_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_prior_publication.rs')))
    if source.exists():
     for label in re.findall(r'(?:header_label|row|wire)\(\d+,"([^\"]+)"',source.read_text()):self.assertLessEqual(len(label),40,label)
    defs+=('#[path='+json.dumps(str(source.resolve()))+']mod prior_view;\n')if source.exists()else'impl RuntimeDomain{fn show_elf_prior_publication(&self,d:&Display,o:&ModemOwner){self.show_elf_own_state(d,o);}}\n'
    code=code.replace('fn main(){',defs+'fn main(){')
    code+=r'''
 {let p=o.old.target.as_mut().unwrap();p.peer=Address{node:0,port:9};let v=p.publication.as_mut().unwrap();v.turn_gates=std::array::from_fn(|i|0x33000000+i as u32);v.grant_gates=std::array::from_fn(|i|0x44000000+i as u32);let g=p.conversion.first.as_mut().unwrap();g.intent=0x12340088;g.armed_at=Some(181);g.advertised_at=Some(182);g.ack_at=Some(183);}
 o.trace.txn4=Some(Txn4{elf_waits:0,received:Some(110),queued:Some(120),published:Some(130),done:Some(140)});
 {let mut p=o.old.target.unwrap().publication.unwrap();p.transaction=3;p.calls=41;p.mask=0x80000005;p.ack=PubAck{sent:51,blocked:52,done_ahead:53,ads_ahead:54,max_age:None};p.turn_gates=std::array::from_fn(|i|0x11000000+i as u32);p.grant_gates=std::array::from_fn(|i|0x22000000+i as u32);let t=o.old.predecessor.as_mut().unwrap();t.publication=Some(p);t.publication_frozen=true;t.grant=Some(PriorGrant{intent:0xabcdef99,converted_at:Some(151),advertised_at:Some(152),ack_at:Some(153)});}
 {let w=o.window.as_mut().unwrap();w.ledger=[Some(Admission{at:Some(170),sequence:50,reason:2,count:0,gates:0,entries:[None;2]});8];w.ledger[0]=Some(Admission{at:Some(150),sequence:1,reason:1,count:2,gates:0x19,entries:[Some(Entry{transaction:3,flags:0x3b,remote_intent:0x12345678,kind:4}),Some(Entry{transaction:4,flags:0x28,remote_intent:u32::MAX,kind:4})]});w.ledger[7]=Some(Admission{at:Some(190),sequence:9,reason:0,count:2,gates:1,entries:[Some(Entry{transaction:3,flags:0x3b,remote_intent:0x12345678,kind:4}),Some(Entry{transaction:4,flags:0x3b,remote_intent:0xabcdef04,kind:4})]});w.ledger_omitted=7;}
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.show_elf_prior_publication(&d,o);};let wire=|n,lane|d.wires.borrow().iter().rev().find(|r|r.0==n&&r.1==lane).map(|r|r.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(values(4),[35,40,45,80,76,96]);assert_eq!(values(8),[10,20,30,40]);assert_eq!(wire(9,3),[80,110,130],"exact pair clock scope differs from FIRST SVC4");assert_eq!(wire(5,2),[41,0x80000005,1,3,224,51,52,53]);assert_eq!(wire(10,2),[17,0xaabbccdd,1,4,224,31,32,33]);assert_eq!(wire(9,2),[3,4,0,9,1,1,1]);assert_eq!(wire(6,3),[0xabcdef99,51,52,53]);assert_eq!(wire(11,3),[0x12340088,81,82,83]);
 assert_eq!(wire(6,2),(0x11000000..0x11000008).collect::<Vec<u32>>());assert_eq!(wire(11,2),(0x33000000..0x33000008).collect::<Vec<u32>>());
 for(i,n)in[(7,0x22000000),(12,0x44000000)]{for lane in 0..2{assert_eq!(wire(i,2+lane),(n+lane as u32*6..n+lane as u32*6+6).collect::<Vec<u32>>());}}
 assert_eq!(wire(13,2),[1,50,1,2,0x19,3,4,7,13]);assert_eq!(wire(13,3),[9,90,0,2,1,3,4,7,13]);assert_eq!(wire(14,2),[3,4,0x3b,0x12345678,4,4,0x28,u32::MAX]);assert_eq!(wire(15,2),[3,4,0x3b,0x12345678,4,4,0x3b,0xabcdef04]);
 assert_eq!(values(17),[24,4,1,0,0,0]);assert_eq!(wire(23,3)[0],24);for i in 0..20{assert_eq!(wire(19+i/4,i%4)[0],if i<4{i as u32+1}else{i as u32+5});}assert_eq!(wire(19,0)[2],0x80011234);
 let n=1080*2340;
 for(row,lane)in[(5,2),(6,2),(6,3),(7,2),(7,3),(9,2),(9,3),(11,2),(12,2),(12,3),(10,2),(13,2),(14,2),(15,2),(24,2),(19,0),(23,3)]{let v=wire(row,lane);let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(row,lane,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"full prior/owner/mask/header width in both buffers");}draw(&r,&o);}
 for(row,label)in[(6,"FIRST3 PRIO0-7 / ID ARM AD ACK"),(9,"PAIR IDS/SCOPE THEN Q PUB OLD_DONE"),(11,"PAIR4 PRIO0-7 / ID ARM AD ACK"),(13,"ADMIT SQ US WHY N GATE TX0 TX1 PROD OMIT"),(14,"FIRST OWNER TX KIND FLAGS ID A THEN B")]{let y=180+row*72;let before=[pixels[y*1080..(y+24)*1080].to_vec(),pixels[n+y*1080..n+(y+24)*1080].to_vec()];d.real.header_label(row,label);for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+24)*1080],"exact section glyphs");}draw(&r,&o);}
 for(lane,meta)in[(1,[0x12345678,0xfedcba98]),(2,[0x11223344,0xaabbccdd]),(3,[u32::MAX;2])]{assert_eq!(&wire(19,lane)[6..8],&meta);}
 let pair=o.old.target.unwrap();for(mode,expected)in[(0,[u32::MAX;8]),(1,[u32::MAX;8]),(2,[u32::MAX;8])]{let p=o.old.target.as_mut().unwrap();if mode==0{p.peer.node=1;}else if mode==1{p.peer=Address{node:0,port:9};p.older_transaction=0xffff;}else{p.older_transaction=3;p.publication.as_mut().unwrap().transaction=5;}draw(&r,&o);let v=wire(10,2);assert_eq!(&v[..2],&expected[..2],"wrong peer/pair/typed publication never supplies TX4 masks");assert_eq!(wire(9,2)[5],if mode==2{1}else{0});assert_eq!(wire(9,2)[6],if mode==2{0}else{u32::MAX});assert_eq!(wire(11,2),[u32::MAX;8]);assert_eq!(wire(12,2),[u32::MAX;6]);assert_eq!(wire(12,3),[u32::MAX;6]);assert_eq!(wire(11,3),if mode==2{vec![0x12340088,81,82,83]}else{vec![u32::MAX;4]});assert_eq!(wire(9,3),if mode==2{vec![80,110,130]}else{vec![u32::MAX;3]});}o.old.target=Some(pair);
 {let prior=o.old.predecessor.as_mut().unwrap();let p=prior.publication.as_mut().unwrap();p.calls=0;p.mask=0;p.ack=PubAck::default();p.turn_gates=[0;8];p.grant_gates=[0;12];prior.publication_frozen=false;}draw(&r,&o);assert_eq!(wire(5,2),[0,0,0,3,224,0,0,0]);
 let with_pub=o.old.target.unwrap();{let p=o.old.target.as_mut().unwrap();p.publication=None;p.publication_frozen=false;}draw(&r,&o);assert_eq!(wire(10,2),[u32::MAX,u32::MAX,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(9,2)[6],u32::MAX);o.old.target=Some(with_pub);
 {let a=o.window.as_mut().unwrap().ledger[0].as_mut().unwrap();a.entries[0].as_mut().unwrap().transaction=u16::MAX;a.entries[0].as_mut().unwrap().kind=6;a.entries[1].as_mut().unwrap().transaction=u16::MAX;a.entries[1].as_mut().unwrap().kind=4;}draw(&r,&o);assert_eq!(wire(14,2)[0],u32::MAX);assert_eq!(wire(14,2)[4],65535);
 {let v=wire(14,2);let y=180+14*72+2*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(14,2,&v.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"typed65535versus unknown physical glyphs");}}
 r.hz=0;draw(&r,&o);assert_eq!(values(4),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,96]);assert_eq!(&wire(6,3)[1..],[u32::MAX;3]);assert_eq!(wire(9,3),[u32::MAX;3]);r.hz=1000000;draw(&r,&o);
 if let Ok(p)=std::env::var("SUNFISH_ELF_PRIOR_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 {let w=o.window.as_mut().unwrap();w.ledger=[None;8];w.ledger_omitted=0;}draw(&r,&o);assert_eq!(wire(13,2),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0,0]);
 {let w=o.window.as_mut().unwrap();w.ledger[0]=Some(Admission{at:Some(150),sequence:1,reason:0,count:0,gates:0,entries:[None;2]});}draw(&r,&o);assert_eq!(wire(13,2),wire(13,3));assert_eq!(&wire(13,2)[7..9],&[0,0]);
 {let rx=o.rx.as_mut().unwrap();rx.count=1;rx.omitted=0;for r in &mut rx.records[1..]{*r=None;}}draw(&r,&o);assert_eq!(values(17),[1,0,1,0,0,0]);let one=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(one,pixels,"present short RX clears omitted middle/tail");
 {let rx=o.rx.as_mut().unwrap();rx.count=0;rx.records.fill(None);}draw(&r,&o);assert_eq!(values(17),[0,0,1,0,0,0]);
 o.old.predecessor=None;o.old.target=None;o.window=None;o.state=None;o.own=None;o.rx=None;o.ef=None;draw(&r,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(wire(5,2),[u32::MAX;8]);assert_eq!(wire(10,2),[u32::MAX;8]);assert_eq!(wire(13,2),[u32::MAX;9]);assert_eq!(wire(24,2),[u32::MAX;8]);assert_eq!(values(17),[u32::MAX;6]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("Both exact prior scopes, grants/admission owner metadata, omissions, type/width/clock/DEL and sparse physical frames passed");
}
'''
    path.write_text(code)
    if capture:=os.getenv('SUNFISH_ELF_PRIOR_CAPTURE'):
     d=Path(capture);d.mkdir(parents=True,exist_ok=True);shutil.copy2(path,d/'panel.rs');args=list(args)+['--emit',f'link,dep-info={d/"panel.d"}']
   z=original(args,*a,**kw)
   if args[0]=='rustc'and os.getenv('SUNFISH_ELF_PRIOR_CAPTURE'):shutil.copy2(args[args.index('-o')+1],Path(os.environ['SUNFISH_ELF_PRIOR_CAPTURE'])/'panel')
   return z
  with patch.object(base.subprocess,'run',side_effect=compile_view):base.Panel('test_exact_state_and_admission_context').test_exact_state_and_admission_context()
if __name__=='__main__':unittest.main()
