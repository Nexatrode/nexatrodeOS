"""Existing owner ledger plus exact TX4 gates on both physical framebuffers."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_elf_admission_receipts_panel_test as base
from sunfish_panel_compile_capture import capture_final
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_prerequisite_chain(self):
  method=next(n for n in ast.walk(ast.parse((ROOT/'tests/sunfish_elf_admission_receipts_panel_test.py').read_text())) if isinstance(n,ast.FunctionDef) and n.name=='test_actual_admission_receipts')
  prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'receipts-fixture','exec'),base.__dict__,ns)
  code=ns['code'];code=code[:code.index(' let draw=')]
  source=Path(os.getenv('SUNFISH_CHAIN_VIEW',str(ROOT/'rust/src/pixel_mpss_elf_prerequisite_chain.rs'))).resolve()
  code=code.replace(str(ROOT/'rust/src/pixel_mpss_elf_admission_receipts.rs'),str(source))
  code=code.replace('struct OldWindow{','struct OldWindow{target:Option<Pair>,').replace('old:OldWindow{','old:OldWindow{target:None,')
  code=code.replace('struct Prior{','struct Prior{grant:Option<Grant>,').replace('Some(Prior{','Some(Prior{grant:None,')
  code=code.replace('[11,12,13,14,16,17,21,25]','[7,8,11,12,13,14,16,17,21,25]')
  code=code.replace('struct Display{','struct Display{titles:RefCell<Vec<(usize,String)>>,').replace('let d=Display{','let d=Display{titles:RefCell::new(vec![]),').replace('fn replace_line(&self,n:usize,s:&str){','fn replace_line(&self,n:usize,s:&str){self.titles.borrow_mut().push((n,s.to_owned()));')
  definitions='''
#[derive(Clone,Copy)]struct Grant{intent:u32,converted_at:Option<u64>,advertised_at:Option<u64>,ack_at:Option<u64>}
#[derive(Clone,Copy)]struct Prearm{queued_flags:u32,first_flags:Option<u32>,first_pass_at:Option<u64>,own_done_at:Option<u64>,passes:u32,first_gate:Option<u8>}
#[derive(Clone,Copy)]struct Conversion{arms:u32,first:Option<Converted>}
#[derive(Clone,Copy)]struct Converted{intent:u32,request_intent:u32,armed_at:Option<u64>,advertised_at:Option<u64>,ack_at:Option<u64>,exit:Option<(u8,Option<u64>)>}
#[derive(Clone,Copy)]struct Pair{older_transaction:u16,newer_transaction:u16,peer:Address,publication:Option<Pub>,publication_frozen:bool,prearm:Prearm,conversion:Conversion}
'''
  code=code.replace('fn main(){',definitions+'\nfn main(){')
  code+=r'''
 o.window.as_mut().unwrap().receipt_count=7;o.window.as_mut().unwrap().receipt_omitted=3;
 o.window.as_mut().unwrap().receipts=std::array::from_fn(|i|Some(Receipt{at:Some(180+i as u64*10),sequence:20+i as u32*2,transaction:if i==3{5}else{3+i as u16},remote_intent:if i==3{0xf1234567}else{0xdead0000+i as u32},remaining:3-i as u8,matched_last_failure:i==0,target:i==3}));
 o.old.predecessor.as_mut().unwrap().grant=Some(Grant{intent:0xf1234567,converted_at:Some(141),advertised_at:Some(142),ack_at:Some(143)});
 o.old.target=Some(Pair{older_transaction:3,newer_transaction:4,peer:Address{node:0,port:9},publication:Some(Pub{transaction:4,bytes:52,calls:19,mask:0x12345678,turn_gates:std::array::from_fn(|i|0x80000000+i as u32),grant_gates:std::array::from_fn(|i|0x90000000+i as u32),ack:PubAck{sent:11,blocked:12,done_ahead:13,ads_ahead:14,max_age:Some(15)}}),publication_frozen:true,prearm:Prearm{queued_flags:0x101,first_flags:Some(0x202),first_pass_at:Some(151),own_done_at:Some(152),passes:17,first_gate:Some(10)},conversion:Conversion{arms:3,first:Some(Converted{intent:0xfedcba98,request_intent:0xdeadbeef,armed_at:Some(153),advertised_at:Some(154),ack_at:Some(155),exit:Some((5,Some(156)))})}});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_prerequisite_chain(&d,o);assert!(d.titles.borrow().iter().any(|(n,t)|*n==1&&t=="ELF PREREQUISITE CHAIN"),"actual prerequisite title on row1");};
 let wire=|n:usize,lane:usize|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert!(d.rows.borrow().iter().any(|(n,_,_)|*n==3));
 assert_eq!(values(2),[0,13,5,7,3,31]);assert_eq!(values(3),[20,90,110,120,70,20]);assert_eq!(values(4),[30,35,40,60,70,90]);
 assert_eq!(values(5),[30,50,65,100,40,25]);assert_eq!(values(6),[1,2,19,0x12345678,4,52]);
 assert_eq!(wire(7,2),(0x80000000..0x80000008).collect::<Vec<_>>());assert_eq!(wire(8,2),(0x90000000..0x90000006).collect::<Vec<_>>());assert_eq!(wire(8,3),(0x90000006..0x9000000c).collect::<Vec<_>>());
 assert_eq!(values(9),[53,54,55,0xfedcba98,0xdeadbeef,3]);assert_eq!(values(10),[51,52,17,0x101,0x202,10]);assert_eq!(values(11),[41,42,43,0xf1234567,5,56]);assert_eq!(values(12),[11,12,13,14,15,1]);assert_eq!(values(13),[0,2,0,0,0,0]);assert_eq!(values(14),[60,70,3,190,0x10102,0x608]);
 for i in 0..8{let a=o.window.as_ref().unwrap().ledger[i].unwrap();assert_eq!(wire(16+i/4,i%4),[60+i as u32*3,2+i as u32*2,a.reason as u32,2,0x1900+i as u32,((0x10+i as u32)<<16)|((0x30+i as u32)<<8)|4,0xf0000000+i as u32,((0x40+i as u32)<<16)|((0x70+i as u32)<<8)|7,0xe0000000+i as u32]);}
 assert_eq!(values(18),[23,24,180,181,190,140]);assert_eq!(values(19),[43,44,181,182,191,141]);assert_eq!(wire(21,0),[1,0x22,0x13,1,7,80,8,16,1,2]);assert_eq!(wire(21,1),[2,0x23,0x14,1,8,81,9,17,0x101,3]);assert_eq!(values(22),[40,45,76,80,65,100]);assert_eq!(values(23),[92,107,2,0xa8,101,202]);
 for i in 0..4{let a=o.window.as_ref().unwrap().receipts[i];assert_eq!(wire(25,i),[a.and_then(|a|a.at).map_or(u32::MAX,|t|(t-100)as u32),a.map_or(u32::MAX,|a|a.sequence),a.map_or(u32::MAX,|a|a.transaction as u32),a.map_or(u32::MAX,|a|a.remote_intent),a.map_or(u32::MAX,|a|a.remaining as u32),a.map_or(u32::MAX,|a|a.matched_last_failure as u32),a.map_or(u32::MAX,|a|a.target as u32)]);}
 let receipt4=wire(25,3);assert_eq!(receipt4,[110,26,5,0xf1234567,0,0,1]);
 let y=180+25*72+3*18;let n=1080*2340;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];d.real.wire_row(25,3,&receipt4.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"fourth receipt full-width physical pixels");}draw(&r,&o);
 // Receipt completion is independent of optional clock availability.
 o.old.predecessor.as_mut().unwrap().done_at=None;draw(&r,&o);assert_eq!(values(12)[5],1,"exact receipt remains complete without clock");
 o.fifo.as_mut().unwrap().finished=false;draw(&r,&o);assert_eq!(values(12)[5],0,"present unfinished receipt window");
 let saved_fifo=o.fifo;o.fifo=None;draw(&r,&o);assert_eq!(values(12)[5],u32::MAX,"absent receipt evidence is unknown");o.fifo=saved_fifo;o.fifo.as_mut().unwrap().finished=true;
 // Missing and measured-empty work captures must remain distinguishable.
 o.work=Some(Work{headers:[None;40],omitted:0});draw(&r,&o);assert_eq!(values(28)[4..],[0,0]);o.work=None;draw(&r,&o);assert_eq!(values(28)[4..],[u32::MAX;2]);o.work=Some(Work{headers:[Some(1);40],omitted:7});draw(&r,&o);
 assert_eq!(values(26),[112,118,0x70,120,15,u32::MAX]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[1,1,3,3,40,7]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_CHAIN_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 // Each tuple component and the publication transaction guards the combined TX4 attribution.
 for which in 0..5{let saved=o.old.target;let p=o.old.target.as_mut().unwrap();match which{0=>p.older_transaction=2,1=>p.newer_transaction=5,2=>p.peer.node=1,3=>p.peer.port=10,_=>p.publication.as_mut().unwrap().transaction=5};draw(&r,&o);assert_eq!(values(6),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(7,2),[u32::MAX;8]);assert_eq!(values(9),[u32::MAX;6]);o.old.target=saved;}
 o.old.target.as_mut().unwrap().publication=None;draw(&r,&o);assert_eq!(values(6),[1,2,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(9)[0],53);
 o.efs[1].as_mut().unwrap().reservation=Some(Token{owner:8,..b});draw(&r,&o);assert_eq!(values(19),[43,u32::MAX,u32::MAX,u32::MAX,191,141]);assert_eq!(wire(21,1)[2..],[u32::MAX;8]);
 o.efs[0].as_mut().unwrap().reservation=None;o.reads.reads[2].as_mut().unwrap().token=None;draw(&r,&o);assert_eq!(wire(21,0)[2],u32::MAX);
 o.window.as_mut().unwrap().ledger[3]=None;draw(&r,&o);assert_eq!(wire(16,3),[u32::MAX;9]);
 r.hz=0;draw(&r,&o);assert_eq!(values(3),[u32::MAX;6]);assert_eq!(values(9),[u32::MAX,u32::MAX,u32::MAX,0xfedcba98,0xdeadbeef,3]);assert_eq!(wire(16,0)[0],u32::MAX);r.hz=1000000;
 o.old.target=None;o.old.predecessor=None;o.fifo=None;o.slots=None;o.window=None;o.reads.reads=[None;8];o.efs=[None;2];o.trace.elf=None;o.work=None;draw(&r,&o);assert_eq!(values(2),[0;6]);assert_eq!(wire(17,3),[u32::MAX;9]);assert_eq!(values(18),[u32::MAX;6]);assert_eq!(wire(25,3),[u32::MAX;7]);assert_eq!(values(28),[0,0,0,u32::MAX,u32::MAX,u32::MAX]);let before=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(before,pixels,"missing evidence clears stale pixels");assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Prerequisite chain: eight exact owner attempts, four receipts, scoped TX4 grant/priority gates, opaque EFS joins, omissions, clockless and missing data; both framebuffers passed");
}
'''
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(os.getenv('SUNFISH_BURST_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code)
   args=['rustc','+nightly-2026-09-25','--edition=2024','-Aprivate_interfaces','--emit',f'link,dep-info={p/"panel.d"}','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')]
   args += [arg for f in ['sunfish-elf-first-slot-turn','sunfish-registry-tx3-wire-headers','sunfish-ipa-registration-reply-headers','sunfish-wrq-post-return-callers'] for arg in ('--cfg',f'feature="{f}"')]
   capture_final(args);subprocess.run(args,check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
