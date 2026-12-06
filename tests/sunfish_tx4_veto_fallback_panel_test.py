"""Actual selected native projection: eight fallback records and retained journal."""
from pathlib import Path
import os,json,subprocess,tempfile,unittest,hashlib
import sunfish_tx4_ack_outcome_panel_test as parent
from sunfish_panel_compile_capture import capture_final
ROOT=Path(__file__).resolve().parents[1]
class Panel(unittest.TestCase):
 def test_actual_fallback_projection(self):
  code=parent.fixture().replace('struct Work{','struct Work{fallback:Fallback,').replace('let mut work=Work{','let mut work=Work{fallback:Fallback::default(),')
  defs='''
#[derive(Clone,Copy,Default)]struct FHeader{at:Option<u64>,command:u16,parameter:u32}
#[derive(Clone,Copy,Default)]struct FRecord{before:Option<u32>,after:Option<u32>,result:u8,header:Option<FHeader>,published_before:Option<bool>,published_after:Option<bool>,rx:Option<(u32,u32)>,priority:Option<u8>,grant:Option<u8>}
#[derive(Clone,Copy,Default)]struct Fallback{calls:u32,omitted:u32,active:bool,finished:bool,records:[Option<FRecord>;8]}
'''
  code=code.replace('fn main(){',defs+'fn main(){')+r'''
 o.old.target.as_mut().unwrap().peer=Address{node:0,port:9};o.work.as_mut().unwrap().peer=Address{node:0,port:9};
 for i in 0..8{o.work.as_mut().unwrap().fallback.records[i]=Some(FRecord{before:Some(0x80000000+i as u32),after:Some(0x80000001+i as u32),result:5,header:Some(FHeader{at:Some(150+i as u64),command:9,parameter:0xf1234567+i as u32}),published_before:Some(false),published_after:Some(i==7),rx:Some((0x87654321+i as u32,0x12345678)),priority:Some(7),grant:Some(0)});}
 o.work.as_mut().unwrap().fallback.calls=12;o.work.as_mut().unwrap().fallback.omitted=4;o.work.as_mut().unwrap().fallback.finished=true;
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected(&d,o);assert!(d.titles.borrow().iter().any(|(n,t)|*n==1&&t=="TX4 VETO FALLBACK"),"selected fallback view");};
 let wire=|n,l|d.wires.borrow().iter().find(|r|r.0==n&&r.1==l).unwrap().2.clone();let positions=[(8,2),(8,3),(9,0),(9,1),(9,2),(9,3),(10,2),(10,3)];draw(&r,&o);
 assert!(!d.rows.borrow().iter().any(|r|r.0==10),"large values overlap fallback lanes2/3");assert_eq!(values(7),[12,4,0,1,41,0x12345678]);
 for(i,(n,l))in positions.into_iter().enumerate(){assert_eq!(wire(n,l),[50+i as u32,0x80000000+i as u32,0x80000001+i as u32,0x05070030|if i==7{2}else{0},9,0xf1234567+i as u32,0x87654321+i as u32,0x12345678]);}
 assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_FALLBACK_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 // Error/interruption preserve unavailable publication and header, no false zero.
 let f=&mut o.work.as_mut().unwrap().fallback;f.active=true;f.finished=false;f.records[0]=Some(FRecord{before:Some(20),published_before:Some(false),..Default::default()});f.records[1]=Some(FRecord{before:Some(21),after:Some(21),published_before:Some(false),result:6,..Default::default()});f.records[7]=None;draw(&r,&o);
 assert_eq!(wire(8,2),[u32::MAX,20,u32::MAX,0x00ffff10,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(8,3)[3],0x06ffff10);assert_eq!(wire(10,3),[u32::MAX;8]);
 // Clockless data keeps non-time scalars; foreign pair/work cannot display old evidence.
 r.hz=0;draw(&r,&o);assert_eq!(wire(9,0)[0],u32::MAX);assert_eq!(wire(9,0)[5],0xf1234569);r.hz=1000000;
 for which in 0..2{let saved=o.old.target;let peer=o.work.as_ref().unwrap().peer;if which==0{o.old.target.as_mut().unwrap().newer_transaction=5;}else{o.work.as_mut().unwrap().peer.port=10;}draw(&r,&o);assert_eq!(&values(7)[..4],&[u32::MAX;4]);assert_eq!(&values(7)[4..],if which==0{&[u32::MAX;2]}else{&[41,0x12345678]});for(n,l)in positions{assert_eq!(wire(n,l),[u32::MAX;8]);}o.old.target=saved;o.work.as_mut().unwrap().peer=peer;}
 o.work=None;draw(&r,&o);assert_eq!(wire(24,3),[u32::MAX;10]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Fallback8 full-width/high/zero/unknown/error/foreign/clockless/missing plus both buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_FALLBACK_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code)
   args=['rustc','+nightly-2026-09-25','--edition=2024','-Aprivate_interfaces','-Adead_code','-Aunreachable_code','--emit',f'link,dep-info={p/"panel.d"}',str(p/'panel.rs'),'-o',str(p/'panel')]
   for f in ['sunfish-elf-first-slot-turn','sunfish-registry-tx3-wire-headers','sunfish-ipa-registration-reply-headers','sunfish-wrq-post-return-callers','sunfish-tx4-ack-outcome','sunfish-registry-tftp-wire','sunfish-tx4-veto-fallback']:args+=['--cfg',f'feature="{f}"']
   capture_final(args);subprocess.run(args,check=True);(p/'compiled-source.json').write_text(json.dumps({'sha256':hashlib.sha256((p/'panel.rs').read_bytes()).hexdigest(),'compiler_args':args},indent=2)+'\n');subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
