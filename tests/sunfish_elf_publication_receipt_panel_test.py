"""Actual selected combined view; independent values and full raster oracles."""
from pathlib import Path
import os,subprocess,json,hashlib,shlex,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_retry_work_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_selected_publication_receipt(self):
  cap={}
  def intercept(args,*a,**kw):
   if args[0]=='rustc':cap.update(args=args,code=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text());raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(base.subprocess,'run',intercept):base.Panel('test_actual_retry_work_panel').test_actual_retry_work_panel()
  except Stop:pass
  src=cap['code'];code=src[:src.index(' r.runtime_started=0;')]
  glyph=src[src.index(' const GLYPHS:'):src.index(' let n=1080*2340;let physical=')]
  code=code.replace('struct Display{','struct Display{empty_clears:RefCell<u32>,').replace('let d=Display{','let d=Display{empty_clears:RefCell::new(0),').replace('fn replace_line(&self,n:usize,s:&str){','fn replace_line(&self,n:usize,s:&str){if n>=2&&s.is_empty(){*self.empty_clears.borrow_mut()+=1;}')
  code+=r'''
 r.runtime_started=0;
 let w=Bw{pass:0,start:u64::MAX,end:u64::MAX,command:0,kind:0,flags:0,transaction:0,parameter:0,result:0};let h=Br{ordinal:0,pass:0,position:0,head:[0;6]};
 let mut j=Between{writers:[w;16],rx:[h;16],writer_count:20,writer_omitted:4,rx_count:19,rx_omitted:3,last_pass:20,lost_passes:2,finished:true,invalidated:false,failed:false,overflow:false,io_arm:Some([0;4]),io_end:Some([20;4])};
 for i in 0..16{j.writers[i]=Bw{pass:i as u32+1,start:300+i as u64,end:320+i as u64,command:5+i as u16,kind:2,flags:0x1f,transaction:3+i as u16,parameter:0xf1230000+i as u32,result:1};j.rx[i]=Br{ordinal:i as u32+1,pass:i as u32+10,position:0xabc000+i as u32,head:core::array::from_fn(|n|0x12340000+i as u32*16+n as u32)};}o.between=Some(j);
 let zero=queue_model::Snapshot{all:Some([0;4]),profile:Some([0;4]),ticks:Some([0;4])};let mut q=queue_model::QueuedWork::begin(Some(10),zero,true);q.finish(Some(510),queue_model::Snapshot{all:Some([2;4]),profile:Some([2;4]),ticks:Some([11,22,33,44])},true);o.queue=Some(q);
 o.domain=Some(phase_model::RegistryDomainCosts{phases:[1,2,3,4,5,6],spans:[500,0,500],operations:8,bad:false,faults:false,seen:true,finished:true});o.tx=Some(tx_model::ElfTransmitWork{arm_calls:Some([0;4]),last_rx_calls:Some([2;4]),window_calls:[Some([0;4]),Some([2;4])],..Default::default()});
 let mut rx=rx_model::ElfReceiveWork{arm_io:Some([100;4]),..Default::default()};
 for i in 1..=24u64{rx.record(Some(RegistryWireHeader{at:Some(500+i),tx:false,command:9,channel:2,parameter:0xfedc0000+i as u32,bytes:72,qrtr:Some([if i==1{6}else{4},0x12345678,0xabcdef12]),qmi:None,del_client:if i==1{Some([0x98765432,0xfedcba98])}else{None},tftp:None}),72,Some([100+i,100+i*2,100+i*3,100+i*4]),i==24);}o.rx=Some(rx);
 o.ef=Some(ElfFifo{armed_at:Some(211),unread_at_arm:32,remote_intent:44,fifo:Fifo{peer_tail_at:Some(222),completion:Some(RxDone{visible_at_close:None,last_absent:Some(333),first_visible:Some(444),bytes_ahead:Some(128)}),finished:true,history_evictions:0},core_done_at:Some(555)});
 o.trace.elf_exchange=Some(Exchange{first_tftp_request:Some(Post{path_kind:"MCFG TMP",opcode:2,source_port:0x4a,body_bytes:65}),source:Address{node:0,port:1},destination:Address{node:1,port:2},transaction:5,wire_bytes:88,qmi_matches_reference:true,completed:true,confirm_rx:1,host_credit:Some(Credit{requested:true,remote_intent:Some(44),completed:true,before_reply:None})});
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{*d.empty_clears.borrow_mut()=0;d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|s|s.as_str()),Some("ELF PUBLISH AND RECEIPT"));};let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();draw(&r,&o);
 if let Ok(case)=std::env::var("SUNFISH_PUBLICATION_RECEIPT_REVIEW_CASE"){
  match case.as_str(){
   "gap"=>{o.tx.as_mut().unwrap().arm_calls=None;draw(&r,&o);assert_eq!(&wire(14,1)[1..],&[u32::MAX;8]);},
   "reset"=>{o.rx.as_mut().unwrap().records[2].as_mut().unwrap().io=Some([101,106,109,112]);draw(&r,&o);assert_eq!(wire(15,1)[5],u32::MAX);},
   "clear"=>assert_eq!(*d.empty_clears.borrow(),0),
   "flags"=>assert_eq!(wire(26,3),[1,1,0,8,0,0,0,0]),
   _=>panic!("unknown review case")
  }return;
 }
 assert_eq!(values(2),[0,1,0,0,0,2]);assert_eq!(values(4),[500,110,390,1,1,1]);assert_eq!(values(5),[20,4,19,3,24,0]);
 for i in 0..16{assert_eq!(wire(6+i/4,i%4),[i as u32+1,300+i as u32,320+i as u32,5+i as u32,2,31,3+i as u32,0xf1230000+i as u32,1]);assert_eq!(wire(10+i/4,i%4),[i as u32+1,i as u32+10,0xabc000+i as u32,0x12340000+i as u32*16,0x12340001+i as u32*16,0x12340002+i as u32*16,0x12340003+i as u32*16,0x12340004+i as u32*16,0x12340005+i as u32*16]);}
 for i in 0..24{let n=i as u32+1;assert_eq!(wire(14+i/2,i%2*2),[n,500+n,0x20009,0xfedc0000+n,72,if i==0{6}else{4},if i==0{0x98765432}else{0x12345678},if i==0{0xfedcba98}else{0xabcdef12},n*72]);assert_eq!(wire(14+i/2,i%2*2+1),[n,1,2,3,4,n,n*2,n*3,n*4]);}
 GLYPH
 let n=1080*2340;let physical=|pixels:&[u32],row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+18)*1080],expected,"bothframe whole lane");}};
 for row in 6..26{for lane in 0..4{physical(&pixels,row,lane,&wire(row,lane));}}let expected=expected_pixels("ELF PUBLISH AND RECEIPT",7,72,1);for b in 0..2{assert_eq!(&pixels[b*n+252*1080..b*n+324*1080],expected);}
 if let Ok(path)=std::env::var("SUNFISH_PUBLICATION_RECEIPT_PPM"){let mut out=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{out.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(path,out).unwrap();}
 // Timing coverage is independent of validation-operation coverage.
 for mode in 0..5{o.tx.as_mut().unwrap().arm_calls=Some([0;4]);o.tx.as_mut().unwrap().last_rx_calls=Some([2;4]);match mode{0=>o.tx.as_mut().unwrap().arm_calls=None,1=>o.tx.as_mut().unwrap().last_rx_calls=None,2=>o.tx.as_mut().unwrap().last_rx_calls=Some([1,2,2,2]),3=>o.tx.as_mut().unwrap().last_rx_calls=Some([u32::MAX;4]),_=>{o.tx.as_mut().unwrap().arm_calls=Some([3;4]);}}draw(&r,&o);assert_eq!(&wire(14,1)[1..],&[u32::MAX;8]);assert_eq!(wire(26,3)[0],0);physical(&pixels,14,1,&wire(14,1));}
 o.tx.as_mut().unwrap().arm_calls=Some([0;4]);o.tx.as_mut().unwrap().last_rx_calls=Some([2;4]);
 let saved=o.rx.as_ref().unwrap().records;
 for sample in [101,u64::MAX]{o.rx.as_mut().unwrap().records[2].as_mut().unwrap().io=Some([sample,106,109,112]);draw(&r,&o);assert_eq!(&wire(15,1)[5..],&[u32::MAX,6,9,12]);assert_eq!(&wire(15,3)[5..],&[u32::MAX,8,12,16]);if sample==101{assert_eq!(&wire(15,3)[1..5],&[3,2,3,4]);}physical(&pixels,15,1,&wire(15,1));physical(&pixels,15,3,&wire(15,3));o.rx.as_mut().unwrap().records=saved;}
 draw(&r,&o);assert_eq!(*d.empty_clears.borrow(),0);assert_eq!(values(3),[120,190,210,220]);assert_eq!(values(26),[222,333,444,128,555,220]);assert_eq!(wire(26,3),[1,1,0,8,0,0,0,0]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(values(28),[1,7,u32::MAX,u32::MAX,u32::MAX,2]);assert_eq!(wire(28,3),[2,0x4a,65]);
 let primary=|row:usize,fields:&[u32]|{let y=180+row*72+27;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,3,27,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+27)*1080],expected);}};primary(3,&[120,190,210,220]);primary(26,&[222,333,444,128,555,220]);primary(27,&[1,0x7fffffff,0,0,4,1]);primary(28,&[1,7,u32::MAX,u32::MAX,u32::MAX,2]);physical(&pixels,26,3,&[1,1,0,8,0,0,0,0]);physical(&pixels,28,3,&[2,0x4a,65]);
 // Inherited identity sentinels are distinct from unavailable diagnostic fields.
 o.between.as_mut().unwrap().writers[0].transaction=u16::MAX;draw(&r,&o);assert_eq!(wire(6,0)[6],65535);o.between.as_mut().unwrap().writers[0].transaction=3;
 // A retained ordinal hole is an interval with unknown cost, never one packet.
 o.rx.as_mut().unwrap().records[1]=None;draw(&r,&o);assert_eq!(wire(14,3),[3,u32::MAX,u32::MAX,u32::MAX,u32::MAX,3,6,9,12]);physical(&pixels,14,3,&wire(14,3));
 o.rx.as_mut().unwrap().records[2].as_mut().unwrap().io=Some([102,u64::MAX,1,112]);draw(&r,&o);assert_eq!(wire(14,3),[3,u32::MAX,u32::MAX,u32::MAX,u32::MAX,2,u32::MAX,u32::MAX,12]);
 for mode in 0..5{o.domain.as_mut().unwrap().faults=false;o.domain.as_mut().unwrap().phases=[1,2,3,4,5,6];o.domain.as_mut().unwrap().operations=8;o.rx.as_mut().unwrap().overflow=false;match mode{0=>o.domain.as_mut().unwrap().faults=true,1=>o.domain.as_mut().unwrap().operations=9,2=>o.domain.as_mut().unwrap().phases=[9999;6],3=>o.rx.as_mut().unwrap().overflow=true,_=>r.hz=0};draw(&r,&o);assert_eq!(&wire(14,1)[1..],&[u32::MAX;8]);physical(&pixels,14,1,&wire(14,1));}
 r.hz=1000000;o.domain=None;draw(&r,&o);assert_eq!(wire(14,1),[1,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);
 o.between=None;o.rx=None;o.queue=None;draw(&r,&o);assert_eq!(wire(6,0),[u32::MAX;9]);assert_eq!(wire(10,0),[u32::MAX;9]);assert_eq!(wire(14,0),[u32::MAX;9]);assert_eq!(wire(14,1),[u32::MAX;9]);assert_eq!(values(4),[u32::MAX;6]);
 let clean=pixels.to_vec();for b in 0..2{pixels[b*n+252*1080..b*n+2268*1080].fill(0x00ff0000);}draw(&r,&o);assert_eq!(clean,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("publication16writers16preRX24receipt header/cost coverage unknowns bothframes passed");
}
'''.replace(' GLYPH',glyph)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_PUBLICATION_RECEIPT_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'panel.rs';f.write_text(code);args=cap['args'].copy();old=Path(next(x for x in args if str(x).endswith('/panel.rs'))).parent;args=[a.replace(str(old),str(p))for a in args];args[args.index('-o')+1]=str(p/'panel');args+=['--cfg','feature="sunfish-elf-publication-receipt"','--emit',f'link,dep-info={p/"panel.d"}'];z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr)
   deps={str(q):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted({Path(x).resolve()for x in shlex.split((p/'panel.d').read_text().splitlines()[0].split(': ',1)[1])})};(p/'compiled-source.json').write_text(json.dumps({'compiler_args':args,'source_sha256':hashlib.sha256(code.encode()).hexdigest(),'binary_sha256':hashlib.sha256((p/'panel').read_bytes()).hexdigest(),'dependency_inputs':deps},indent=2)+'\n');z=subprocess.run([str(p/'panel')],capture_output=True,text=True);print(z.stdout,flush=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
