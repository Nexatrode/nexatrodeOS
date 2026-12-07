"""Selected combined writer/outcome view, using actual physical framebuffers."""
from pathlib import Path
import os,json,hashlib,re,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_tx4_elf_writer_panel_test as parent
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_selected_outcome(self):
  captured={}
  def capture(args,*a,**kw):
   if args[0]=='rustc':captured['args']=args;captured['code']=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text();raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(parent.subprocess,'run',side_effect=capture):parent.CombinedPanel('test_actual_combined_panel').test_actual_combined_panel()
  except Stop:pass
  code=captured['code'];code=code[:code.index(' o.work=Some(work);o.ops_calls=Some')];code=code.replace('assert!((16..=25).contains(&n)&&lane<4);','assert!(((16..=25).contains(&n)||n==4)&&lane<4);')
  code=code.replace('struct Display{','struct Display{titles:RefCell<Vec<String>>,').replace('let d=Display{','let d=Display{titles:RefCell::new(vec![]),').replace('fn replace_line(&self,n:usize,s:&str){','fn replace_line(&self,n:usize,s:&str){self.titles.borrow_mut().push(s.to_owned());')
  code=code.replace('struct Exchange{','struct Exchange{first_tftp_request:Option<Post>,').replace('Exchange{source:','Exchange{first_tftp_request:None,source:')
  code=code.replace('struct ModemOwner{','struct ModemOwner{ipa:Option<IpaReport>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{ipa:None,').replace('impl ModemOwner{','impl ModemOwner{fn linux_ipa_report(&self)->Option<IpaReport>{self.ipa}')
  declarations='''
#[derive(Clone,Copy)]struct Post{path_kind:&'static str,opcode:u16,source_port:u32,body_bytes:u32}
#[derive(Clone,Copy)]struct IpaProtocol{modem_ready:bool,qmi_uc_ready:bool,indication_requested:bool,indication_sent:bool,initial_boot:bool}
#[derive(Clone,Copy)]struct IpaReport{protocol:Option<IpaProtocol>,protocol_complete:bool,failed:bool,pending_record:bool,record_queued:bool,held_response:bool,pending_message_id:Option<u16>,responses_accepted:u32}
'''
  src=Path(os.getenv('SUNFISH_QUEUED_OUTCOME_VIEW',str(ROOT/'rust/src/pixel_mpss_elf_queued_turn_outcome.rs'))).resolve();entry=Path(os.getenv('SUNFISH_QUEUED_OUTCOME_ENTRY',str(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs'))).read_text();entry=re.sub(r'/\* ELF_RECEIPT_LEDGER_BEGIN \*/\n.*?/\* ELF_RECEIPT_LEDGER_END \*/\n','',entry,flags=re.S);entry=re.sub(r'/\* ELF_FULL_OUTCOME_BEGIN \*/\n.*?/\* ELF_FULL_OUTCOME_END \*/\n','',entry,flags=re.S);m=re.search(r'fn show_elf_writer_receipt[^\n]*\{\n(/\* ELF_QUEUED_OUTCOME_BEGIN \*/.*?/\* ELF_QUEUED_OUTCOME_END \*/)',entry,re.S)
  if src.exists():declarations+='#[path='+json.dumps(str(src))+']mod outcome;\n'
  declarations+='impl RuntimeDomain{fn selected(&self,d:&Display,o:&ModemOwner){let owner=o;'+(m[1]if m else'')+'self.show_tx4_elf_writer(d,owner);}}\n'
  code=code.replace('fn main(){',declarations+'fn main(){')+r'''
 let ep=Pub{transaction:5,bytes:88,calls:55,mask:0xdeadbeef,turn_gates:std::array::from_fn(|i|100+i as u32),grant_gates:std::array::from_fn(|i|200+i as u32),ack:PubAck{sent:301,blocked:302,done_ahead:303,ads_ahead:304,max_age:Some(19)}};
 o.window.as_mut().unwrap().writer=Writer{first:Some(170),last:Some(208),total:Some(25),max_gap:Some(8),passes:10,timed:9,omitted:2,finished:true,active:true,regressed:false,publication:Some(ep),records:std::array::from_fn(|i|Some(Rec{start:Some(171+i as u64*4),end:Some(174+i as u64*4),command:9,kind:4,flags:3,transaction:5,parameter:0x100+i as u32,result:1}))};
 o.work=Some(work);o.trace.elf_exchange=Some(Exchange{first_tftp_request:Some(Post{path_kind:"MCFG TMP",opcode:1,source_port:0xf1234567,body_bytes:0x87654321}),source:Address{node:0,port:9},destination:Address{node:1,port:0x4003},transaction:5,wire_bytes:88,qmi_matches_reference:true,completed:true,confirm_rx:0,host_credit:Some(Credit{requested:true,before_reply:None,remote_intent:Some(0xfedcba98),completed:true})});
 o.ipa=Some(IpaReport{protocol:Some(IpaProtocol{modem_ready:true,qmi_uc_ready:true,indication_requested:true,indication_sent:true,initial_boot:true}),protocol_complete:true,failed:false,pending_record:false,record_queued:false,held_response:false,pending_message_id:None,responses_accepted:7});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();r.selected(&d,o);assert!(d.titles.borrow().iter().any(|t|t=="ELF QUEUED TURN OUTCOME"));};draw(&r,&o);
 assert_eq!(values(4),[1,7,0x21f,u32::MAX,7,2]);assert_eq!(values(26),[15,112,118,119,120,112]);let ports=||d.wires.borrow().iter().find(|(n,l,_)|*n==4&&*l==3).unwrap().2.clone();assert_eq!(ports(),[1,0xf1234567,0x87654321]);assert_eq!(values(28),[0,40,0,0,8]);assert_eq!(d.wires.borrow().iter().filter(|(n,_,_)|*n>=16).count(),40);assert_eq!(values(27)[..4],[1,0x7fffffff,0,0]);assert_eq!(values(8),[55,0xdeadbeef,5,88,19]);assert_eq!(values(9),[100,101,102,103,104,105]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_QUEUED_OUTCOME_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 for n in [0usize,8,9]{o.work=Some(work);o.work.as_mut().unwrap().headers[n..].fill(None);draw(&r,&o);assert_eq!(values(28)[0],u32::from(n<=8));assert_eq!(d.wires.borrow().iter().filter(|(r,_,_)|*r>=16).count(),n);if n<=8{for i in 0..8{assert_eq!(values(18+i),[71+i as u32*4,74+i as u32*4,0x09430005,0x100+i as u32,1]);}}if n==8{o.work.as_mut().unwrap().headers[8]=Some(h);}}
 let saved=o.ipa;for bit in 0..10{o.ipa=Some(IpaReport{protocol:Some(IpaProtocol{modem_ready:bit==0,qmi_uc_ready:bit==1,indication_requested:bit==2,indication_sent:bit==3,initial_boot:bit==9}),protocol_complete:bit==4,failed:bit==5,pending_record:bit==6,record_queued:bit==7,held_response:bit==8,pending_message_id:None,responses_accepted:7});draw(&r,&o);assert_eq!(values(4)[2],1<<bit);}o.ipa=saved;
 for bit in 0..3{o.trace.elf_exchange.as_mut().unwrap().host_credit=Some(Credit{requested:bit==0,before_reply:None,remote_intent:if bit==1{Some(0x44)}else{None},completed:bit==2});draw(&r,&o);assert_eq!(values(4)[1],1<<bit);}o.trace.elf_exchange.as_mut().unwrap().host_credit=Some(Credit{requested:true,before_reply:None,remote_intent:Some(0xfedcba98),completed:true});
 for(kind,path)in ["SERVER CHECK","MCFG TMP","OTA FIREWALL RULESET","MODEM EFS","WLANMDSP MBN","OTHER PATH","unknown"].into_iter().enumerate(){o.trace.elf_exchange.as_mut().unwrap().first_tftp_request.as_mut().unwrap().path_kind=path;draw(&r,&o);assert_eq!(values(4)[5],kind as u32+1);}
 o.ipa.as_mut().unwrap().protocol_complete=false;o.ipa.as_mut().unwrap().pending_record=true;o.ipa.as_mut().unwrap().record_queued=true;o.ipa.as_mut().unwrap().held_response=true;o.ipa.as_mut().unwrap().failed=true;o.ipa.as_mut().unwrap().pending_message_id=Some(0x35);o.trace.elf_exchange.as_mut().unwrap().host_credit.as_mut().unwrap().completed=false;draw(&r,&o);assert_eq!(&values(4)[1..5],&[3,0x3ef,0x35,7]);o.ipa.as_mut().unwrap().protocol=None;draw(&r,&o);assert_eq!(values(4)[2],u32::MAX);
 o.trace.elf_exchange=None;o.ipa=None;draw(&r,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(ports(),[u32::MAX;3]);r.hz=0;draw(&r,&o);assert_eq!(values(26),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,112]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Selected writer plus exact startup outcomes, full-width ports, unknowns, modes and both buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_QUEUED_OUTCOME_CAPTURE',tmp));p.mkdir(parents=True,exist_ok=True);(p/'panel.rs').write_text(code);args=captured['args'];args[next(i for i,x in enumerate(args)if str(x).endswith('/panel.rs'))]=str(p/'panel.rs');args[args.index('-o')+1]=str(p/'panel');args+=['--cfg','feature="sunfish-elf-queued-turn-outcome"','--emit',f'link,dep-info={p/"panel.d"}'];z=subprocess.run(args,capture_output=True,text=True);assert z.returncode==0,z.stderr;(p/'compiled-source.json').write_text(json.dumps({'sha256':hashlib.sha256((p/'panel.rs').read_bytes()).hexdigest(),'compiler_args':args},indent=2)+'\n');subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
