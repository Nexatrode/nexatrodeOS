"""Actual direct renderer: existing TX4 pair, gates, I/O attribution and outcomes."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_elf_admission_ledger_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Tx4WindowPanel(unittest.TestCase):
 def test_actual_tx4_publication_window(self):
  tree=ast.parse((ROOT/'tests/sunfish_elf_admission_ledger_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_admission_ledger_overlay');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'ledger-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index('\n for i in 0..8')]
  declarations=r'''
#[derive(Clone,Copy,Default)]struct Choice{at:Option<u64>,command:u16,parameter:u32,transaction:Option<u16>,result:u8}
#[derive(Clone,Copy,Default)]struct Pre{queued_flags:u32,first_pass_at:Option<u64>,first_flags:Option<u32>,first_gate:Option<u8>,first_choice:Option<Choice>,passes:u32,own_done_at:Option<u64>}
#[derive(Clone,Copy,Default)]struct EntryConv{at:Option<u64>,flags:u32,backing:Option<u32>,token_request:Option<u32>,gate:Option<u8>}
#[derive(Clone,Copy,Default)]struct Conv{intent:u32,request_intent:u32,packed_len_sent:u32,length_consistent:bool,armed_at:Option<u64>,entry:Option<EntryConv>,choice:Option<Choice>,exit:Option<(u8,Option<u64>)>,advertised_at:Option<u64>,ack_at:Option<u64>,credit_nodes:Option<u32>,credit_ports:Option<u32>}
#[derive(Clone,Copy,Default)]struct Conversion{arms:u32,first:Option<Conv>}
#[derive(Clone,Copy)]struct Pair{older_transaction:u16,newer_transaction:u16,peer:Address,publication_frozen:bool,publication:Option<Pub>,prearm:Pre,conversion:Conversion}
#[derive(Clone,Copy,Default)]struct IoTrace{queued_at:Option<u64>,first_enter_at:Option<u64>,first_end_at:Option<u64>,arm_at:Option<u64>,first_parts:Option<[u64;4]>,arm_parts:Option<[u64;4]>}
impl IoTrace{fn delta(&self,arm:bool)->Option<[u64;4]>{if arm{self.arm_parts}else{self.first_parts}}fn total(&self,arm:bool)->Option<u64>{Some(self.delta(arm)?.iter().sum())}}
'''
  code=code.replace('struct OldWindow{','struct OldWindow{target:Option<Pair>,').replace('OldWindow{predecessor:','OldWindow{target:None,predecessor:')
  code=code.replace('struct ModemOwner{','struct ModemOwner{prearmio:Option<IoTrace>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{prearmio:None,').replace('impl ModemOwner{','impl ModemOwner{fn registry_prearm_io(&self)->Option<IoTrace>{self.prearmio}')
  code=code.replace('struct Txn4{','struct Txn4{elf_waits:u32,').replace('Some(Txn4{','Some(Txn4{elf_waits:0,')
  source=os.getenv('SUNFISH_TX4_WINDOW_SOURCE',str(ROOT/'rust/src/pixel_mpss_tx4_publication_window.rs'));code=code.replace('fn main(){',declarations+'\n#[path='+json.dumps(source)+']mod tx4_window;\nfn main(){')
  code+=r'''
 let publication=Pub{transaction:4,bytes:224,calls:17,mask:0xaabbccdd,turn_gates:std::array::from_fn(|i|10+i as u32),grant_gates:std::array::from_fn(|i|20+i as u32),ack:PubAck{sent:31,blocked:32,done_ahead:33,ads_ahead:34,max_age:None}};
 let choice=Choice{at:Some(185),command:8,parameter:1,transaction:None,result:1};
 let conv=Conv{intent:0xdeadbeef,request_intent:0xabcdef12,packed_len_sent:0x00e00000,length_consistent:true,armed_at:Some(310),entry:Some(EntryConv{at:Some(320),flags:0x23,backing:Some(0x76543210),token_request:Some(0x65432109),gate:Some(11)}),choice:Some(Choice{at:Some(330),command:9,parameter:0x19,transaction:Some(4),result:2}),exit:Some((2,Some(340))),advertised_at:Some(350),ack_at:Some(360),credit_nodes:Some(0x12345678),credit_ports:Some(0x87654321)};
 o.old.target=Some(Pair{older_transaction:3,newer_transaction:4,peer:Address{node:0x11111111,port:0x22222222},publication_frozen:true,publication:Some(publication),prearm:Pre{queued_flags:0x12,first_pass_at:Some(184),first_flags:Some(0x34),first_gate:Some(2),first_choice:Some(choice),passes:3,own_done_at:Some(160)},conversion:Conversion{arms:7,first:Some(conv)}});
 o.prearmio=Some(IoTrace{queued_at:Some(140),first_enter_at:Some(180),first_end_at:Some(190),arm_at:Some(310),first_parts:Some([1,2,3,4]),arm_parts:Some([11,22,33,44])});o.trace.txn4=Some(Txn4{elf_waits:2,received:Some(120),queued:Some(140),published:Some(450),done:Some(480)});

 for i in 0..2{o.window.as_mut().unwrap().ledger[i]=Some(Admission{at:Some(201+i as u64*10),sequence:1+i as u32,reason:1+i as u8,count:2,gates:if i==0{0x19}else{1},entries:[Some(Entry{transaction:3,flags:0x3b,kind:4,remote_intent:4}),Some(Entry{transaction:4,flags:if i==0{0x28}else{0x3b},kind:4,remote_intent:if i==0{u32::MAX}else{0x10}})]});}
 for i in 0..2{let base=140+i as u64*30;o.reads.reads[2+i]=Some(Read{kind:2,peer:Address{node:0,port:0x22},flags:0xbf,token:None,received:None,dispatched:None,queued:None,published:Some(base),done:Some(base+10),close:Some(base+20),opcode:5,number:1,reply_bytes:19,local_port:0x5002,attempts:1});}
 d.rows.borrow_mut().clear();r.show_tx4_publication_window(&d,&o);
 assert_eq!(values(2),[0,3,4,0x11111111,0x22222222,2]);assert_eq!(values(3),[20,40,350,380,20,90]);assert_eq!(values(4),[110,120,u32::MAX,u32::MAX,u32::MAX,90]);
 assert_eq!(values(5),[40,80,84,90,60,210]);assert_eq!(values(6),[3,2,0x12,0x34,0xffff0008,1]);assert_eq!(values(7),[1,10,110,11,22,33]);assert_eq!(values(8),[44,17,0xaabbccdd,7,224]);assert_eq!(values(9),[10,11,12,13,14,15]);assert_eq!(values(10),[16,17,20,21,22,23]);assert_eq!(values(11),[24,25,26,27,28,29]);assert_eq!(values(12),[30,31,31,32,33,34]);
 assert_eq!(values(13),[0xdeadbeef,0xabcdef12,0x00e00000,1]);assert_eq!(values(14),[210,220,230,240,2,11]);assert_eq!(values(15),[0x00040009,0x19,2,250,260]);assert_eq!(values(16),[0x23,0x76543210,0x65432109,0x12345678,0x87654321]);assert_eq!(values(17),[101,1,0x19,0x00042804,u32::MAX]);assert_eq!(values(18),[111,2,1,0x00043b04,0x10]);assert_eq!(values(21),[40,50,60,70,80,90]);assert_eq!(values(19),[35,40,45,75,76,80]);assert_eq!(values(20),[0x60,1,3,40,310]);assert_eq!(values(22),[30,35,40,3,0,u32::MAX]);assert_eq!(values(26),[310,130,140,20]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[2,85,260]);assert_eq!(d.rows.borrow().len(),27);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_TX4_WINDOW_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 o.old.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=5;r.show_tx4_publication_window(&d,&o);assert_eq!(values(8),[44,u32::MAX,u32::MAX,7,u32::MAX]);assert_eq!(values(9),[u32::MAX;6]);o.old.target.as_mut().unwrap().publication=Some(publication);
 r.hz=0;r.show_tx4_publication_window(&d,&o);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(values(6),[3,2,0x12,0x34,0xffff0008,1]);assert_eq!(values(7),[1,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);r.hz=1000000;
 o.old.target.as_mut().unwrap().publication_frozen=false;r.show_tx4_publication_window(&d,&o);assert_eq!(values(2)[5],1);
 o.old.target.as_mut().unwrap().newer_transaction=9;r.show_tx4_publication_window(&d,&o);assert_eq!(values(2),[0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0]);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(values(8),[u32::MAX,u32::MAX,u32::MAX,0,u32::MAX]);assert_eq!(values(13),[u32::MAX;4]);
 o.old.target=None;o.trace.elf=None;o.trace.txn4=None;o.trace.elf_exchange=None;o.window=None;o.ef=None;o.fifo=None;r.show_tx4_publication_window(&d,&o);assert_eq!(values(3),[u32::MAX;6]);assert_eq!(values(25),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,15]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("Direct TX4 renderer: exact pair/snapshot validation, all gates, distinct I/O categories, conversion clocks, absence, high service slots and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
