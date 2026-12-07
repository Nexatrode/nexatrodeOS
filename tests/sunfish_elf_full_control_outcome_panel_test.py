"""Actual selected full control journals with live startup outcome overlay."""
from pathlib import Path
import os,re,json,hashlib,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_normal_announcement_panel_test as parent
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_selected_full_control(self):
  capture={}
  def save(args,*a,**kw):
   if args[0]=='rustc':capture['args']=args;capture['code']=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text();raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(parent.subprocess,'run',side_effect=save):parent.Panel('test_normal_return_status_retains_all_journals').test_normal_return_status_retains_all_journals()
  except Stop:pass
  code=capture['code'].split(' o.normal=Some(NormalReturn')[0];code=code.replace('struct Exchange{','struct Exchange{first_tftp_request:Option<Post>,').replace('Exchange{source:','Exchange{first_tftp_request:None,source:');code=code.replace('struct Display{','struct Display{titles:RefCell<Vec<String>>,').replace('let d=Display{','let d=Display{titles:RefCell::new(vec![]),').replace('fn replace_line(&self,n:usize,s:&str){','fn replace_line(&self,n:usize,s:&str){self.titles.borrow_mut().push(s.to_owned());')
  source=Path(os.getenv('SUNFISH_FULL_OUTCOME_VIEW',str(ROOT/'rust/src/pixel_mpss_elf_full_control_outcome.rs')));entry=Path(os.getenv('SUNFISH_FULL_OUTCOME_ENTRY',str(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs'))).read_text();m=re.search(r'fn show_elf_writer_receipt[^\n]*\{\n(/\* ELF_FULL_OUTCOME_BEGIN \*/.*?/\* ELF_FULL_OUTCOME_END \*/)',entry,re.S)
  defs="#[derive(Clone,Copy)]struct Post{path_kind:&'static str,opcode:u16,source_port:u32,body_bytes:u32}\n"
  if source.exists():defs+='#[path='+json.dumps(str(source.resolve()))+']mod full_outcome;\n'
  defs+='impl RuntimeDomain{fn selected(&self,d:&Display,owner:&ModemOwner){'+(m[1]if m else'')+'self.show_elf_normal_announcement(d,owner);}}\n';code=code.replace('fn main(){',defs+'fn main(){')+r'''
 let x=o.trace.elf_exchange.as_mut().unwrap();x.qmi_matches_reference=true;x.host_credit=Some(Credit{requested:true,remote_intent:Some(0xfedcba98),completed:true,before_reply:None});x.first_tftp_request=Some(Post{path_kind:"MCFG TMP",opcode:1,source_port:0xf1234567,body_bytes:0x87654321});
 let ripa=o.ipa.as_mut().unwrap();let p=ripa.protocol.as_mut().unwrap();p.modem_ready=true;p.qmi_uc_ready=true;p.indication_requested=true;p.indication_sent=true;p.initial_boot=false;ripa.protocol_complete=true;ripa.failed=false;ripa.pending_record=false;ripa.record_queued=false;ripa.held_response=false;ripa.pending_message_id=None;ripa.responses_accepted=7;
 o.normal=Some(NormalReturn{control:0x12345678,elf:0xabcdef46,attempts:1,committed:1,result:1,own_done:true});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected(&d,o);assert!(d.titles.borrow().iter().any(|t|t=="ELF FULL CONTROL OUTCOME"));};let wire=|n,lane|d.wires.borrow().iter().rev().find(|r|r.0==n&&r.1==lane).map(|r|r.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(values(28),[1,7,0x1f,u32::MAX,7,2]);assert_eq!(wire(28,3),[1,0xf1234567,0x87654321]);assert_eq!(wire(25,3),[1,0x12345678,0xabcdef46,1,1,1,1]);assert_eq!(values(4),[20,4,30,14,20,0xdeadbeef]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);
 for i in 0..16{assert_eq!(wire(6+i/4,i%4),[i as u32+1,100+i as u32,101+i as u32,0xffff,4,3,5,0xfedcba98,1]);assert_eq!(wire(11+i/4,i%4),[i as u32+1,i as u32,0x3ff8,0x80011234,0xfedcba98,0x10203040,0xffffffff,0x11223344,0x55667788]);}for i in 0..24{assert_eq!(wire(19+i/4,i%4)[0],i as u32+1);}assert_eq!(wire(15,2),(100..108).collect::<Vec<u32>>());assert_eq!(wire(25,2),(206..212).collect::<Vec<u32>>());
 let n=1080*2340;let y=180+28*72;let label_before=pixels[y*1080..(y+24)*1080].to_vec();d.real.replace_line(28,"");d.real.header_label(28,"BODY HOST IPA PENDING RESP POST");assert_eq!(label_before,pixels[y*1080..(y+24)*1080],"no stale parent label glyphs");draw(&r,&o);let fresh=pixels.to_vec();r.show_elf_normal_announcement(&d,&o);for row in 2..28{let y=180+row*72;for b in 0..2{assert_eq!(&fresh[b*n+y*1080..b*n+(y+72)*1080],&pixels[b*n+y*1080..b*n+(y+72)*1080],"full journal/context rows unchanged {row}");}}draw(&r,&o);assert_eq!(&pixels[..n],&pixels[n..]);
 if let Ok(p)=std::env::var("SUNFISH_FULL_OUTCOME_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 let saved=o.ipa;for bit in 0..10{let rp=o.ipa.as_mut().unwrap();let p=rp.protocol.as_mut().unwrap();p.modem_ready=bit==0;p.qmi_uc_ready=bit==1;p.indication_requested=bit==2;p.indication_sent=bit==3;p.initial_boot=bit==9;rp.protocol_complete=bit==4;rp.failed=bit==5;rp.pending_record=bit==6;rp.record_queued=bit==7;rp.held_response=bit==8;draw(&r,&o);assert_eq!(values(28)[2],1<<bit);}o.ipa=saved;
 for bit in 0..3{o.trace.elf_exchange.as_mut().unwrap().host_credit=Some(Credit{requested:bit==0,remote_intent:if bit==1{Some(0x44)}else{None},completed:bit==2,before_reply:None});draw(&r,&o);assert_eq!(values(28)[1],1<<bit);}for(i,path)in["SERVER CHECK","MCFG TMP","OTA FIREWALL RULESET","MODEM EFS","WLANMDSP MBN","OTHER PATH","unknown"].into_iter().enumerate(){o.trace.elf_exchange.as_mut().unwrap().first_tftp_request.as_mut().unwrap().path_kind=path;draw(&r,&o);assert_eq!(values(28)[5],i as u32+1);}
 r.hz=0;draw(&r,&o);assert_eq!(&wire(6,0)[1..3],&[u32::MAX;2]);assert_eq!(&values(28)[..2],&[1,4]);o.trace.elf_exchange=None;o.ipa=None;o.between=None;o.window=None;o.rx=None;o.normal=None;draw(&r,&o);assert_eq!(values(28),[u32::MAX;6]);assert_eq!(wire(28,3),[u32::MAX;3]);assert_eq!(values(4),[u32::MAX;6]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("Selected full16writers16preRX24postRX, exact gates/normal return, independent outcomes/unknowns and both frames passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_FULL_OUTCOME_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code);args=capture['args'];args[next(i for i,x in enumerate(args)if str(x).endswith('/panel.rs'))]=str(p/'panel.rs');args[args.index('-o')+1]=str(p/'panel');args+=['--cfg','feature="sunfish-elf-full-control-outcome"','--emit',f'link,dep-info={p/"panel.d"}'];z=subprocess.run(args,capture_output=True,text=True);assert z.returncode==0,z.stderr;(p/'compiled-source.json').write_text(json.dumps({'sha256':hashlib.sha256((p/'panel.rs').read_bytes()).hexdigest(),'compiler_args':args},indent=2)+'\n');subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
