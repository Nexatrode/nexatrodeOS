"""Actual selected retained receipt/cost ledger, independent fields and pixels."""
from pathlib import Path
import os,re,json,hashlib,subprocess,tempfile,shutil,shlex,unittest
from unittest.mock import patch
import sunfish_elf_full_control_outcome_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_selected_receipt_ledger(self):
  captured={}
  def capture(args,*a,**kw):
   if args[0]=='rustc':captured.update(args=args,code=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text());raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(base.subprocess,'run',side_effect=capture):base.Panel('test_selected_full_control').test_selected_full_control()
  except Stop:pass
  code=captured['code'].split(' let x=o.trace.elf_exchange')[0]
  code=code.replace('struct RuntimeDomain{','struct RuntimeDomain{elf_service_io:[u32;4],elf_runtime_phases:Phases,').replace('let mut r=RuntimeDomain{','let mut r=RuntimeDomain{elf_service_io:[9,8,1,0],elf_runtime_phases:Phases{times:Some([100,200,300,600]),calls:[3,4],invalid:false},')
  src=Path(os.getenv('SUNFISH_RECEIPT_LEDGER_VIEW',str(ROOT/'rust/src/pixel_mpss_elf_receipt_cost_ledger.rs')))
  entry=Path(os.getenv('SUNFISH_RECEIPT_LEDGER_ENTRY',str(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs'))).read_text();m=re.search(r'fn show_elf_writer_receipt[^\n]*\{\n(/\* ELF_RECEIPT_LEDGER_BEGIN \*/.*?/\* ELF_RECEIPT_LEDGER_END \*/)',entry,re.S)
  defs='struct Phases{times:Option<[u64;4]>,calls:[u32;2],invalid:bool}impl Phases{fn summary(&self)->Option<[u64;4]>{if self.invalid{None}else{self.times}}}\n'
  if src.exists():defs+='#[path='+json.dumps(str(src.resolve()))+']mod receipt_ledger;\n'
  defs+='impl RuntimeDomain{fn selected_receipt(&self,d:&Display,owner:&ModemOwner){'+(m[1]if m else'')+'self.show_elf_full_control_outcome(d,owner);}}\n';code=code.replace('fn main(){',defs+'fn main(){')+r'''
 let x=o.trace.elf_exchange.as_mut().unwrap();x.qmi_matches_reference=true;x.host_credit=Some(Credit{requested:true,remote_intent:Some(0xfedcba98),completed:true,before_reply:None});x.first_tftp_request=Some(Post{path_kind:"MCFG TMP",opcode:1,source_port:0xf1234567,body_bytes:0x87654321});let ri=o.ipa.as_mut().unwrap();let ip=ri.protocol.as_mut().unwrap();ip.modem_ready=true;ip.qmi_uc_ready=true;ip.indication_requested=true;ip.indication_sent=true;ip.initial_boot=false;ri.protocol_complete=true;ri.failed=false;ri.pending_record=false;ri.record_queued=false;ri.held_response=false;ri.pending_message_id=None;ri.responses_accepted=7;
 o.normal=Some(NormalReturn{control:0x12345678,elf:0xabcdef45,attempts:2,committed:1,result:1,own_done:true});
 let mut rx=rx_model::ElfReceiveWork{arm_io:Some([1000,2000,3000,4000]),..Default::default()};
 for i in 0..24u64{rx.record(Some(RegistryWireHeader{at:Some(500+i*10),tx:false,command:9,channel:0x8001,parameter:0xfedcba98,bytes:72,qrtr:Some([if i==0{6}else{4},0x11223344,0xaabbccdd]),qmi:None,del_client:if i==0{Some([0x12345678,0xf1234567])}else{None},tftp:None}),72,Some([1000+(i+1)*10,2000+(i+1)*20,3000+(i+1)*30,4000+(i+1)*40]),i==23);}o.rx=Some(rx);
 let mut tx=tx_model::ElfTransmitWork{bytes:Some(0),arm_calls:Some([10,20,30,40]),last_rx_calls:Some([21,42,63,84]),..Default::default()};
 for i in 0..8u64{tx.record(Some(RegistryWireHeader{at:Some(600+i),tx:true,command:9,channel:0x8001,parameter:0xfedcba98,bytes:88,qrtr:Some([1,0x11223344,0xaabbccdd]),qmi:Some((2,0xffff,0x21)),del_client:None,tftp:None}),88,Some([1000+(i+1)*5,2000+(i+1)*10,3000+(i+1)*15,4000+(i+1)*20]),Some([11+i as u32,22+i as u32*2,33+i as u32*3,44+i as u32*4]));}o.tx=Some(tx);
 o.costs=Some(cost_model::ElfCheckedCosts{arm:Some([100;8]),arm_calls:Some([10;8]),last:Some([1000;8]),last_calls:Some([20;8])});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected_receipt(&d,o);assert_eq!(d.titles.borrow().last().map(|t|t.as_str()),Some("ELF RECEIPT COST LEDGER"));};let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(values(4),[20,4,30,14,20,0xdeadbeef]);assert_eq!(wire(4,3),[100,200,300,600,3,4,0]);assert_eq!(wire(5,2),[8,0,0,0,0,704,0]);assert_eq!(wire(5,3),[11,22,33,44,9,8,1,0]);
 for i in 0..24{let n=i as u32+1;assert_eq!(wire(6+i/4,i%4),[n,n*10,n*20,n*30,n*40,10,20,30,40]);let h=wire(19+i/4,i%4);assert_eq!(h,[n,400+i as u32*10,0x80010009,0xfedcba98,72,if i==0{6}else{4},if i==0{0x12345678}else{0x11223344},if i==0{0xf1234567}else{0xaabbccdd},n*72]);}
 for i in 0..8{let n=i as u32+1;assert_eq!(wire(12+i/2,i%2*2),[n,500+i as u32,0x80010009,0xfedcba98,88,1,0x11223344,0xaabbccdd,0xffff0021]);assert_eq!(wire(12+i/2,i%2*2+1),[n*5,n*10,n*15,n*20,n,n*2,n*3,n*4,1]);}
 assert_eq!(wire(25,3),[1,0x12345678,0xabcdef45,2,1,1,1]);assert_eq!(wire(26,2),[900;8]);assert_eq!(wire(26,3),[10;8]);assert_eq!(values(28),[1,7,0x1f,u32::MAX,7,2]);assert_eq!(wire(28,3),[1,0xf1234567,0x87654321]);
 let n=1080*2340;assert_eq!(&pixels[..n],&pixels[n..]);
 let title_y=180+72;let title=[pixels[title_y*1080..(title_y+72)*1080].to_vec(),pixels[n+title_y*1080..n+(title_y+72)*1080].to_vec()];d.real.replace_line(1,"ELF RECEIPT COST LEDGER");for b in 0..2{assert_eq!(title[b],pixels[b*n+title_y*1080..b*n+(title_y+72)*1080],"independent final physical title full72scanlines both buffers");}draw(&r,&o);

 for (row,lane)in(6..=15).flat_map(|r|(0..4).map(move|l|(r,l))).chain([(4,3),(5,2),(5,3),(25,2),(25,3),(26,2),(26,3),(28,3)]){draw(&r,&o);let fields=wire(row,lane);let y=180+row*72+lane*18;let before=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];for b in 0..2{pixels[b*n+y*1080..b*n+(y+18)*1080].fill(0x00122b52);}d.real.wire_row(row,lane,&fields.iter().map(|v|(*v,8)).collect::<Vec<_>>());for b in 0..2{assert_eq!(before[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"independent full18scanline fullwidth field rendering");}}
 draw(&r,&o);let actual=pixels.to_vec();r.show_elf_full_control_outcome(&d,&o);for row in[2,3,16,17,18,19,20,21,22,23,24,25,27,28]{let y=180+row*72;for b in 0..2{assert_eq!(&actual[b*n+y*1080..b*n+(y+72)*1080],&pixels[b*n+y*1080..b*n+(y+72)*1080],"independent unchanged fullparent row");}}draw(&r,&o);
 if let Ok(path)=std::env::var("SUNFISH_RECEIPT_LEDGER_PPM"){let mut out=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{out.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(path,out).unwrap();}
 let saved=o.rx.as_mut().unwrap().records[1];o.rx.as_mut().unwrap().records[1]=None;draw(&r,&o);assert_eq!(wire(6,1),[3,30,60,90,120,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);assert_eq!(wire(19,1)[0],3);o.rx.as_mut().unwrap().records[1]=saved;
 // A retained ordinal hole must never be treated as one adjacent packet.
 o.rx.as_mut().unwrap().records[4].as_mut().unwrap().ordinal=99;draw(&r,&o);assert_eq!(&wire(7,0)[5..],&[u32::MAX;4]);assert_eq!(&wire(7,1)[5..],&[u32::MAX;4]);o.rx.as_mut().unwrap().records[4].as_mut().unwrap().ordinal=5;
 o.rx.as_mut().unwrap().records[1].as_mut().unwrap().io=Some([1,2040,u64::MAX,4080]);draw(&r,&o);assert_eq!(wire(6,1),[2,u32::MAX,40,u32::MAX,80,u32::MAX,20,u32::MAX,40]);o.rx.as_mut().unwrap().records[1].as_mut().unwrap().io=None;draw(&r,&o);assert_eq!(wire(6,1),[2,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);
 r.elf_runtime_phases.invalid=true;draw(&r,&o);assert_eq!(wire(4,3),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,3,4,1]);r.elf_runtime_phases.invalid=false;r.elf_runtime_phases.times=None;draw(&r,&o);assert_eq!(wire(4,3),[u32::MAX,u32::MAX,u32::MAX,u32::MAX,3,4,0]);
 r.hz=0;draw(&r,&o);assert_eq!(&wire(6,0)[1..],&[u32::MAX;8]);assert_eq!(&wire(12,1)[..4],&[u32::MAX;4]);assert_eq!(&wire(12,1)[4..],&[1,2,3,4,1]);assert_eq!(wire(26,2),[u32::MAX;8]);assert_eq!(wire(26,3),[10;8]);r.hz=1000000;
 let saved=o.ipa;for bit in 0..10{let rp=o.ipa.as_mut().unwrap();let p=rp.protocol.as_mut().unwrap();p.modem_ready=bit==0;p.qmi_uc_ready=bit==1;p.indication_requested=bit==2;p.indication_sent=bit==3;p.initial_boot=bit==9;rp.protocol_complete=bit==4;rp.failed=bit==5;rp.pending_record=bit==6;rp.record_queued=bit==7;rp.held_response=bit==8;draw(&r,&o);assert_eq!(values(28)[2],1<<bit);}o.ipa=saved;
 for bit in 0..3{o.trace.elf_exchange.as_mut().unwrap().host_credit=Some(Credit{requested:bit==0,remote_intent:if bit==1{Some(0x44)}else{None},completed:bit==2,before_reply:None});draw(&r,&o);assert_eq!(values(28)[1],1<<bit);}for(i,path)in["SERVER CHECK","MCFG TMP","OTA FIREWALL RULESET","MODEM EFS","WLANMDSP MBN","OTHER PATH","unknown"].into_iter().enumerate(){o.trace.elf_exchange.as_mut().unwrap().first_tftp_request.as_mut().unwrap().path_kind=path;draw(&r,&o);assert_eq!(values(28)[5],i as u32+1);}

 // Separate live failed/pending from historical IPA completion.
 let live=o.ipa.as_mut().unwrap();live.failed=true;live.pending_record=true;live.pending_message_id=Some(0x1234);draw(&r,&o);assert_eq!(values(27)[0],1);assert_ne!(values(28)[2]&0x60,0);assert_eq!(values(28)[3],0x1234);
 // Decode mutually exclusive post-write application metadata and unknowns.
 let saved=o.tx.as_ref().unwrap().records[0];let h=o.tx.as_mut().unwrap().records[0].as_mut().unwrap().header.as_mut().unwrap();h.qmi=None;h.tftp=Some([0x12345678,0]);draw(&r,&o);assert_eq!(wire(12,0)[8],0x12345678);assert_eq!(wire(12,1)[8],2);
 o.tx.as_mut().unwrap().records[0].as_mut().unwrap().header.as_mut().unwrap().qmi=Some((2,3,4));draw(&r,&o);assert_eq!(wire(12,0)[8],u32::MAX);assert_eq!(wire(12,1)[8],3);
 let h=o.tx.as_mut().unwrap().records[0].as_mut().unwrap().header.as_mut().unwrap();h.qmi=None;h.tftp=None;h.qrtr=Some([6,1,2]);h.del_client=None;draw(&r,&o);assert_eq!(&wire(12,0)[6..8],&[u32::MAX;2]);assert_eq!(wire(12,1)[8],0);o.tx.as_mut().unwrap().records[0]=saved;
 let mut many=rx_model::ElfReceiveWork{arm_io:Some([0;4]),..Default::default()};for i in 1..=40u64{many.record(None,8,Some([i;4]),i==40);}o.rx=Some(many);draw(&r,&o);assert_eq!(values(17),[40,16,1,40,40,0]);for i in 0..24{let ordinal=if i<4{i+1}else{i+17};assert_eq!(wire(6+i/4,i%4)[0],ordinal as u32);assert_eq!(wire(19+i/4,i%4)[0],ordinal as u32);}assert_eq!(&wire(7,0)[5..],&[u32::MAX;4]);assert_eq!(&wire(7,1)[5..],&[1;4]);
 let mut many=tx_model::ElfTransmitWork{bytes:Some(0),..Default::default()};for _ in 0..20{many.record(None,8,None,None);}o.tx=Some(many);draw(&r,&o);assert_eq!(wire(5,2),[20,12,20,20,0,160,0]);for i in 0..8{assert_eq!(wire(12+i/2,i%2*2)[0],if i<2{i as u32+1}else{i as u32+13});}assert_eq!(&wire(5,3)[..4],&[u32::MAX;4]);
 o.rx=None;o.tx=None;o.costs=None;o.normal=None;o.ipa=None;o.trace.elf_exchange=None;draw(&r,&o);assert_eq!(wire(6,0),[u32::MAX;9]);assert_eq!(wire(12,0),[u32::MAX;9]);assert_eq!(wire(12,1),[u32::MAX;9]);assert_eq!(wire(5,2),[u32::MAX;7]);assert_eq!(wire(26,2),[u32::MAX;8]);assert_eq!(values(28),[u32::MAX;6]);assert_eq!(wire(28,3),[u32::MAX;3]);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..n],&pixels[n..]);for row in 6..=11{for lane in 0..4{draw(&r,&o);let y=180+row*72+lane*18;let actual=[pixels[y*1080..(y+18)*1080].to_vec(),pixels[n+y*1080..n+(y+18)*1080].to_vec()];for b in 0..2{pixels[b*n+y*1080..b*n+(y+18)*1080].fill(0x00122b52);}d.real.wire_row(row,lane,&[(u32::MAX,8);9]);for b in 0..2{assert_eq!(actual[b],pixels[b*n+y*1080..b*n+(y+18)*1080],"independent unknown-cost width full18scanlines both buffers");}}}println!("Retained24RXcost/header,8TXcost/calls,adjacency,phases,unknowns,fullwidthandbothbuffers passed");
}
'''
  code=code.replace('"ELF RECEIPT COST LEDGER"',json.dumps(os.getenv('SUNFISH_RECEIPT_LEDGER_TITLE','ELF RECEIPT COST LEDGER')))
  with tempfile.TemporaryDirectory()as tmp:
   d=Path(tmp);file=d/'panel.rs';file.write_text(code);args=captured['args'].copy();args=[a.replace(str(Path(next(x for x in args if str(x).endswith('/panel.rs'))).parent),str(d)) for a in args];args[args.index('-o')+1]=str(d/'panel');args=[str(file)if str(a).endswith('/panel.rs')else a for a in args]+['--cfg','feature="sunfish-elf-receipt-cost-ledger"']
   if extra:=os.getenv('SUNFISH_RECEIPT_LEDGER_EXTRA_FEATURE'):args+=['--cfg',f'feature="{extra}"']
   binary=d/'panel';out=None
   if capture:=os.getenv('SUNFISH_RECEIPT_LEDGER_CAPTURE'):
    out=Path(capture);out.mkdir(parents=True,exist_ok=True);shutil.copy2(file,out/'panel.rs');args=[str(out/'panel.rs')if a==str(file)else a for a in args];binary=out/'panel';args[args.index('-o')+1]=str(binary);args+=['--emit',f'link,dep-info={out/"panel.d"}']
   def inputs(dep):
    paths={Path(f).resolve()for f in shlex.split(dep.read_text().splitlines()[0].split(': ',1)[1])};return {str(f):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(paths)}
   before=None
   if out:
    pre=args.copy();pre[pre.index('--emit')+1]=f'dep-info={out/"panel-pre.d"}';pre=pre[:-2]+['--emit',f'dep-info={out/"panel-pre.d"}'];z=subprocess.run(pre,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);before=inputs(out/'panel-pre.d')
   z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr)
   if out:
    self.assertIn(str(out/'panel.rs'),(out/'panel.d').read_text(),'persistent compiled fixture must be in real dep-info');after=inputs(out/'panel.d');self.assertEqual(before,after,'compiler inputs changed during build')
    (out/'compiled-source.json').write_text(json.dumps({'path':str(out/'panel.rs'),'sha256':hashlib.sha256(code.encode()).hexdigest(),'compiler_args':args,'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'dependency_inputs':after,'entry_path':str(Path(os.getenv('SUNFISH_RECEIPT_LEDGER_ENTRY',str(ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs'))).resolve()),'entry_sha256':hashlib.sha256(entry.encode()).hexdigest()},indent=2)+'\n')
   z=subprocess.run([str(binary)],capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);print(z.stdout,flush=True)
if __name__=='__main__':unittest.main()
