"""Actual selected outcome view plus every retained control header on both buffers."""
from pathlib import Path
import json,os,re,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_tx4_publication_chain_panel_test as parent
from sunfish_panel_compile_capture import capture_final
ROOT=Path(__file__).resolve().parents[1]
class StopCapture(Exception):pass
def fixture():
 captured={}
 def save(args,*a,**kw):
  if args[0]=='rustc':captured['code']=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text();raise StopCapture()
  raise AssertionError(args)
 try:
  with patch.object(parent.subprocess,'run',side_effect=save):parent.Panel('test_actual_tx4_publication_chain').test_actual_tx4_publication_chain()
 except StopCapture:pass
 code=captured['code'];code=code[:code.index(' let draw=')]
 code=code.replace('struct Pair{','struct Pair{ack_followup:AckOutcome,').replace('Pair{queued_at:','Pair{ack_followup:AckOutcome::default(),queued_at:').replace('Pair{publication:','Pair{ack_followup:AckOutcome::default(),publication:')
 code=code.replace('assert!(n<29&&lane<4);','assert!(n<29&&lane<4);assert!(v.iter().map(|(_,w)|w+1).sum::<usize>()*12<=1080-48);')
 code=code.replace('struct Display{','struct Display{titles:RefCell<Vec<(usize,String)>>,').replace('let d=Display{','let d=Display{titles:RefCell::new(vec![]),').replace('fn replace_line(&self,n:usize,s:&str){','fn replace_line(&self,n:usize,s:&str){self.titles.borrow_mut().push((n,s.to_owned()));')
 # Parent allows only its old wire rows. New dense journal/gate rows are independently checked for width.
 code=code.replace('n<29&&s.len()<=40','n<29&&s.len()<=(1080-48)/(6*3)')
 code=re.sub(r'assert!\(\(\[[^\n]*?\]\.contains\(&n\)\)\&\&lane<4\);','assert!(n<29&&lane<4);',code)
 defs='''
#[derive(Clone,Copy,Default)]struct AckOutcome{started:bool,finished:bool,result:u8,command:Option<u16>,parameter:u32,published_before:Option<bool>,published_after:Option<bool>,rx_veto:bool,fresh_rx:Option<(u32,u32)>,work_before:Option<u32>,work_after:Option<u32>}
'''
 entry=Path(os.getenv('SUNFISH_ACK_OUTCOME_ENTRY',str(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs'))).read_text();entry=re.sub(r'/\* ELF_RECEIPT_LEDGER_BEGIN \*/\n.*?/\* ELF_RECEIPT_LEDGER_END \*/\n','',entry,flags=re.S);entry=re.sub(r'/\* ELF_FULL_OUTCOME_BEGIN \*/\n.*?/\* ELF_FULL_OUTCOME_END \*/\n','',entry,flags=re.S);entry=re.sub(r'/\* ELF_QUEUED_OUTCOME_BEGIN \*/\n.*?/\* ELF_QUEUED_OUTCOME_END \*/\n','',entry,flags=re.S);m=re.search(r'fn show_elf_writer_receipt[^\n]*\{\n(/\* TX4_ACK_OUTCOME_BEGIN \*/.*?/\* TX4_ACK_OUTCOME_END \*/)',entry,re.S)
 if m:
  source=Path(os.getenv('SUNFISH_ACK_OUTCOME_VIEW',str(ROOT/'rust/src/pixel_mpss_tx4_ack_outcome.rs'))).resolve();defs+='#[path='+json.dumps(str(source))+']mod ack_outcome;\n'
 defs+='impl RuntimeDomain{fn selected(&self,d:&Display,owner:&ModemOwner){'+(m[1]if m else'')+'self.show_tx4_publication_chain(d,owner);}}\n'
 return code.replace('fn main(){',defs+'fn main(){')
class Panel(unittest.TestCase):
 def test_actual_selected_outcome(self):
  code=fixture()+r'''
 o.old.target.as_mut().unwrap().peer=Address{node:0,port:9};o.work.as_mut().unwrap().peer=Address{node:0,port:9};
 o.old.target.as_mut().unwrap().ack_followup=AckOutcome{started:true,finished:true,result:5,command:Some(9),parameter:0xf1234567,published_before:Some(false),published_after:Some(false),rx_veto:false,fresh_rx:None,work_before:Some(20),work_after:Some(21)};
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected(&d,o);assert!(d.titles.borrow().iter().any(|(n,t)|*n==1&&t=="TX4 ACK FOLLOWUP OUTCOME"),"selected exact ACK outcome view");};let wire=|n,lane|d.wires.borrow().iter().find(|r|r.0==n&&r.1==lane).unwrap().2.clone();draw(&r,&o);
 assert_eq!(values(2),[0,1,2,1,1,5]);assert_eq!(values(3),[50,65,100,20,90,110]);assert_eq!(values(4),[15,70,20,120,3,0]);assert_eq!(values(5),[20,21,9,0xf1234567,0,0]);assert_eq!(values(6),[0,u32::MAX,u32::MAX,3,4,9]);
 assert_eq!(wire(8,2),(400..408).collect::<Vec<_>>());assert_eq!(wire(9,2),(500..506).collect::<Vec<_>>());assert_eq!(wire(9,3),(506..512).collect::<Vec<_>>());
 assert_eq!(values(10),[41,0x12345678,4,240,301,302]);assert_eq!(values(11),[40,350,1,20,20,40]);assert_eq!(values(12),[7,0,0,0,303,304]);
 for i in 0..40{let h=o.work.as_ref().unwrap().headers[i].unwrap();let q=h.qrtr;let meta=if i==0||i==2{[u32::MAX;2]}else if i==1{[0xfedcba98,0x12345678]}else if i==3{[0x11223344,0xaabbccdd]}else{q.map(|q|[q[1],q[2]]).unwrap_or([u32::MAX;2])};assert_eq!(wire(15+i/4,i%4),[50+i as u32,u32::from(h.tx),(u32::from(h.channel)<<16)|u32::from(h.command),h.parameter,u32::from(h.bytes),q.map_or(u32::MAX,|q|q[0]),meta[0],meta[1],h.qmi.map_or(u32::MAX,|q|(u32::from(q.1)<<16)|u32::from(q.2)),h.qmi.map_or(u32::MAX,|q|u32::from(q.0))]);}
 assert_eq!(values(26),[112,115,118,0x70,119,120]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ACK_OUTCOME_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 for (n,l)in[(15,3),(24,3)]{let y=180+n*72+l*18;let before=pixels[y*1080..(y+18)*1080].to_vec();let v=wire(n,l);d.real.wire_row(n,l,&v.iter().enumerate().map(|(i,v)|(*v,if i==1{1}else{8})).collect::<Vec<_>>());assert_eq!(before,pixels[y*1080..(y+18)*1080]);}
 // Exact full publication is distinct from a DATA callback on a credit/other packet.
 o.old.target.as_mut().unwrap().ack_followup.published_after=Some(true);draw(&r,&o);assert_eq!(values(5)[5],1);
 let a=&mut o.old.target.as_mut().unwrap().ack_followup;a.result=1;a.command=None;a.parameter=u32::MAX;a.published_after=Some(false);a.rx_veto=true;a.fresh_rx=Some((0x87654321,0x12345678));draw(&r,&o);assert_eq!(values(5),[20,21,u32::MAX,u32::MAX,0,0]);assert_eq!(values(6)[..3],[1,0x87654321,0x12345678]);
 let a=&mut o.old.target.as_mut().unwrap().ack_followup;a.result=6;a.published_after=None;draw(&r,&o);assert_eq!(values(2)[5],6);assert_eq!(values(5)[5],u32::MAX);assert_eq!(values(6)[0],u32::MAX,"error cannot claim observed non-veto");o.old.target.as_mut().unwrap().ack_followup.finished=false;draw(&r,&o);assert_eq!(values(6)[0],u32::MAX,"interrupted attempt has unknown veto state");
 for which in 0..5{let saved=o.old.target;let p=o.old.target.as_mut().unwrap();match which{0=>p.older_transaction=2,1=>p.newer_transaction=5,2=>p.peer.node=1,3=>p.peer.port=10,_=>p.publication.as_mut().unwrap().transaction=5};draw(&r,&o);assert_eq!(values(2),[0,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(wire(8,2),[u32::MAX;8]);assert_eq!(wire(15,0),[u32::MAX;10]);o.old.target=saved;}
 o.old.target.as_mut().unwrap().ack_followup=AckOutcome::default();draw(&r,&o);assert_eq!(values(2)[3..],[0,0,0]);assert_eq!(values(5),[u32::MAX;6],"no attempted header is zero");o.old.target.as_mut().unwrap().ack_followup=AckOutcome{started:true,finished:true,result:5,command:Some(0),parameter:0,..AckOutcome::default()};draw(&r,&o);assert_eq!(&values(5)[2..4],&[0,0]);
 o.work.as_mut().unwrap().headers[2]=None;draw(&r,&o);assert_eq!(wire(15,2),[u32::MAX;10]);o.work.as_mut().unwrap().peer.port=10;draw(&r,&o);assert_eq!(wire(15,0),[u32::MAX;10]);o.work.as_mut().unwrap().peer.port=9;
 r.hz=0;draw(&r,&o);assert_eq!(values(3),[u32::MAX;6]);assert_eq!(wire(15,0)[0],u32::MAX);assert_eq!(wire(15,0)[2],0x80010002);r.hz=1000000;
 o.work=None;o.old.target=None;o.window=None;draw(&r,&o);assert_eq!(values(11),[u32::MAX;6]);assert_eq!(wire(24,3),[u32::MAX;10]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Exact ACK outcome, full40headers, opaque-scope distinctions, unknown/zero/error/veto/missing/holes and both buffers passed");
}

'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_BURST_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code)
   args=['rustc','+nightly-2026-09-25','--edition=2024','-Aprivate_interfaces','-Adead_code','-Aunreachable_code','--emit',f'link,dep-info={p/"panel.d"}',str(p/'panel.rs'),'-o',str(p/'panel')]
   for f in ['sunfish-elf-first-slot-turn','sunfish-registry-tx3-wire-headers','sunfish-ipa-registration-reply-headers','sunfish-wrq-post-return-callers','sunfish-tx4-ack-outcome','sunfish-registry-tftp-wire']:args+=['--cfg',f'feature="{f}"']
   capture_final(args);subprocess.run(args,check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
