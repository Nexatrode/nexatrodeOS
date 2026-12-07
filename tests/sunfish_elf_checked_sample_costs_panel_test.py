"""Real selected direct caller projection with complete physical field oracles."""
from pathlib import Path
import os,json,hashlib,shlex,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_receipt_cost_ledger_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_selected_checked_sample_costs(self):
  cap={}
  def intercept(args,*a,**kw):
   if args[0]=='rustc':cap.update(args=args,code=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text());raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(base.subprocess,'run',intercept):base.Panel('test_selected_receipt_ledger').test_selected_receipt_ledger()
  except Stop:pass
  code=cap['code'].split(' let x=o.trace.elf_exchange')[0]
  if display:=os.getenv('SUNFISH_CHECKED_PHYSICAL_VIEW'):code=code.replace(str(ROOT/'rust/src/pixel_probe_display.rs'),display)
  code=code.replace('struct ModemOwner{','struct ModemOwner{samples:Option<sample_model::ElfSampleCosts>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{samples:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_sample_costs(&self)->Option<&sample_model::ElfSampleCosts>{self.samples.as_ref()}')
  view=Path(os.getenv('SUNFISH_CHECKED_SAMPLE_VIEW',str(ROOT/'rust/src/pixel_mpss_elf_checked_sample_costs.rs'))).resolve();defs='#[path='+json.dumps(str(ROOT/'rust/src/qcom_elf_sample_costs.rs'))+']mod sample_model;\n'
  if view.exists():defs+='#[path='+json.dumps(str(view))+']mod checked_samples;\n'
  code=code.replace('fn main(){',defs+'fn main(){')+r'''
 let mut scope=sample_model::ElfSampleCosts::default();let zero=sample_model::ElfSampleCounters{ticks:Some([0;3]),calls:Some([0;3])};for i in 0..32u32{let k=scope.begin(Some([0xabcdef00+i,0xf1230000+i])).unwrap();scope.end(k,zero,sample_model::ElfSampleCounters{ticks:Some([1+i as u64,2+i as u64*2,3+i as u64*3]),calls:Some([1+i,2+i*2,3+i*3])},i%3==0);}for site in[Some([33,44]),None]{let k=scope.begin(site).unwrap();scope.end(k,zero,Default::default(),false);}o.samples=Some(scope);
 let mut rx=rx_model::ElfReceiveWork{arm_io:Some([0;4]),..Default::default()};for i in 1..=24u64{rx.record(Some(RegistryWireHeader{at:Some(500+i),tx:false,command:14,channel:0x8001,parameter:0xfedcba98,bytes:8,qrtr:None,qmi:None,del_client:None,tftp:None}),8,Some([i,i*2,i*3,i*4]),i==24);}o.rx=Some(rx);let mut tx=tx_model::ElfTransmitWork{bytes:Some(0),arm_calls:Some([0;4]),last_rx_calls:Some([8,16,24,32]),..Default::default()};for _ in 0..20{tx.record(None,8,None,None);}o.tx=Some(tx);
 let x=o.trace.elf_exchange.as_mut().unwrap();x.qmi_matches_reference=true;x.host_credit=Some(Credit{requested:true,remote_intent:Some(0x44),completed:true,before_reply:None});x.first_tftp_request=Some(Post{path_kind:"MCFG TMP",opcode:1,source_port:0xf1234567,body_bytes:0x87654321});let ri=o.ipa.as_mut().unwrap();let ip=ri.protocol.as_mut().unwrap();ip.modem_ready=true;ip.qmi_uc_ready=true;ip.indication_requested=true;ip.indication_sent=true;ip.initial_boot=false;ri.protocol_complete=true;ri.failed=false;ri.pending_record=false;ri.record_queued=false;ri.held_response=false;ri.pending_message_id=None;ri.responses_accepted=7;
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected_receipt(&d,o);assert_eq!(d.titles.borrow().last().map(|t|t.as_str()),Some("ELF CHECKED SAMPLE COSTS"));};let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(wire(5,2),[34,11,32,2,u32::MAX,0,0]);assert_eq!(wire(5,3),[8,16,24,32,9,8,1,0]);for i in 0..32{let n=i as u32+1;assert_eq!(wire(6+i/4,i%4),[0xabcdef00+i as u32,0xf1230000+i as u32,1,u32::from(i%3==0),n,n*2,n*3,n*6,0]);}assert_eq!(wire(14,2),[2,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0x3f]);assert_eq!(wire(15,2),[24,48,72,96]);assert_eq!(wire(15,3),[20,12,20,20,0,160,0]);assert_eq!(values(28),[1,7,0x1f,u32::MAX,7,2]);assert_eq!(wire(28,3),[1,0xf1234567,0x87654321]);
 const GLYPHS:[[u8;7];36]=[
 [14,17,17,31,17,17,17],[30,17,17,30,17,17,30],[14,17,16,16,16,17,14],[30,17,17,17,17,17,30],[31,16,16,30,16,16,31],[31,16,16,30,16,16,16],
 [14,17,16,23,17,17,15],[17,17,17,31,17,17,17],[14,4,4,4,4,4,14],[7,2,2,2,18,18,12],[17,18,20,24,20,18,17],[16,16,16,16,16,16,31],
 [17,27,21,21,17,17,17],[17,25,21,19,17,17,17],[14,17,17,17,17,17,14],[30,17,17,30,16,16,16],[14,17,17,17,21,18,13],[30,17,17,30,20,18,17],
 [15,16,16,14,1,1,30],[31,4,4,4,4,4,4],[17,17,17,17,17,17,14],[17,17,17,17,17,10,4],[17,17,17,21,21,21,10],[17,17,10,4,10,17,17],[17,17,10,4,4,4,4],[31,1,2,4,8,16,31],
 [14,17,19,21,25,17,14],[4,12,4,4,4,4,14],[14,17,1,2,4,8,31],[30,1,1,14,1,1,30],[2,6,10,18,31,2,2],[31,16,16,30,1,1,30],[14,16,16,30,17,17,14],[31,1,2,4,8,8,8],[14,17,17,14,17,17,14],[14,17,17,15,1,1,14]];
 // Independent glyph raster: never calls any production Display method.
 fn expected_pixels(text:&str,scale:usize,height:usize,row:usize)->Vec<u32>{let mut out=vec![0x00122b52;1080*height];let ink=if row%2==0{0x0000e5e5}else{0x00f4f7ff};for(index,ch)in text.bytes().enumerate(){let glyph=match ch{b'A'..=b'Z'=>GLYPHS[(ch-b'A')as usize],b'0'..=b'9'=>GLYPHS[26+(ch-b'0')as usize],_=>continue};for y in 0..7*scale{for x in 0..5*scale{let column=48+index*6*scale+x;assert!(column<1080&&y<height);if glyph[y/scale]&(16>>(x/scale))!=0{out[y*1080+column]=ink;}}}}out}
 let n=1080*2340;let verify_lane=|pixels:&mut Vec<u32>,row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+18)*1080],expected,"independent whole18scanline fullwidth bothframes");}};
 for(row,lane)in(6..=13).flat_map(|r|(0..4).map(move|l|(r,l))).chain([(5,2),(5,3),(14,2),(15,2),(15,3)]){draw(&r,&o);verify_lane(&mut pixels,row,lane,&wire(row,lane));}
 draw(&r,&o);let y=252;let expected=expected_pixels("ELF CHECKED SAMPLE COSTS",7,72,1);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+72)*1080],expected,"independent final physical title");}draw(&r,&o);let initial=pixels.to_vec();r.show_elf_receipt_cost_ledger_parent(&d,&o);for row in[2,3,4,16,17,18,19,20,21,22,23,24,25,26,27,28]{let y=180+row*72;for b in 0..2{assert_eq!(&initial[b*n+y*1080..b*n+(y+72)*1080],&pixels[b*n+y*1080..b*n+(y+72)*1080],"preserved parent context");}}draw(&r,&o);
 if let Ok(path)=std::env::var("SUNFISH_CHECKED_SAMPLE_PPM"){let mut out=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{out.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(path,out).unwrap();}
 o.samples.as_mut().unwrap().begin(Some([0xabcdef00,0xf1230000]));draw(&r,&o);assert_eq!(wire(5,2)[4],0);assert_eq!(wire(6,0)[7],u32::MAX);assert_eq!(wire(6,0)[8],0x100);verify_lane(&mut pixels,6,0,&wire(6,0));r.hz=0;draw(&r,&o);assert_eq!(wire(6,1)[7],u32::MAX);assert_eq!(wire(6,1)[4],2);verify_lane(&mut pixels,6,1,&wire(6,1));r.hz=1000000;
 let mut other=sample_model::ElfSampleCosts::default();assert_eq!(other.begin(None),Some(32));o.samples=Some(other);draw(&r,&o);assert_eq!(wire(5,2)[4],32);assert_eq!(wire(14,2),[1,0,0,0,0,u32::MAX,0x100]);verify_lane(&mut pixels,14,2,&wire(14,2));o.samples.as_mut().unwrap().invalid=true;o.samples.as_mut().unwrap().overflow=true;draw(&r,&o);assert_eq!(&wire(5,2)[5..],&[1,1]);
 let mut bad=sample_model::ElfSampleCosts::default();let k=bad.begin(Some([u32::MAX-1,u32::MAX-1])).unwrap();bad.end(k,sample_model::ElfSampleCounters{ticks:Some([10;3]),calls:Some([10;3])},sample_model::ElfSampleCounters{ticks:Some([9;3]),calls:Some([9;3])},true);o.samples=Some(bad);draw(&r,&o);assert_eq!(wire(6,0),[u32::MAX-1,u32::MAX-1,1,1,u32::MAX,u32::MAX,u32::MAX,u32::MAX,0xbf]);verify_lane(&mut pixels,6,0,&wire(6,0));
 o.samples=Some(Default::default());draw(&r,&o);assert_eq!(wire(5,2),[0,0,0,0,u32::MAX,0,0]);assert_eq!(wire(14,2),[0;7]);o.samples=None;draw(&r,&o);assert_eq!(wire(5,2),[u32::MAX;7]);assert_eq!(wire(14,2),[u32::MAX;7]);for i in 0..32{draw(&r,&o);assert_eq!(wire(6+i/4,i%4),[u32::MAX;9]);verify_lane(&mut pixels,6+i/4,i%4,&[u32::MAX;9]);}draw(&r,&o);let sparse=pixels.to_vec();pixels.fill(0);draw(&r,&o);assert_eq!(sparse,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("Checked32sample bins,OTHER,pending,unknown,source widths,physical title and bothframes passed");
}
'''
  # Compile an independent parent view for context comparison, without child delegation.
  parent=(ROOT/'rust/src/pixel_mpss_elf_receipt_cost_ledger.rs').read_text();import re
  parent=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',parent,flags=re.S).replace('//!','//').replace('fn show_elf_receipt_cost_ledger(','fn show_elf_receipt_cost_ledger_parent(');code=code.replace('fn main(){','mod parent_view{use super::*;'+parent+'}\nfn main(){')
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_CHECKED_SAMPLE_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'panel.rs';f.write_text(code);args=cap['args'].copy();old=Path(next(x for x in args if str(x).endswith('/panel.rs'))).parent;args=[a.replace(str(old),str(p))for a in args];args[args.index('-o')+1]=str(p/'panel');args+=['--cfg','feature="sunfish-elf-full-service-costs"','--cfg','feature="sunfish-elf-checked-sample-costs"','--emit',f'link,dep-info={p/"panel.d"}']
   def inputs(dep):return {str(q):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted({Path(x).resolve()for x in shlex.split(dep.read_text().splitlines()[0].split(': ',1)[1])})}
   pre=args.copy();pre[pre.index('--emit')+1]=f'dep-info={p/"panel-pre.d"}';pre=pre[:-2]+['--emit',f'dep-info={p/"panel-pre.d"}'];z=subprocess.run(pre,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);before=inputs(p/'panel-pre.d');z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);after=inputs(p/'panel.d');self.assertEqual(before,after)
   entry=ROOT/'rust/src/pixel_mpss_elf_writer_receipt.rs';(p/'compiled-source.json').write_text(json.dumps({'path':str(f),'sha256':hashlib.sha256(code.encode()).hexdigest(),'compiler_args':args,'binary_sha256':hashlib.sha256((p/'panel').read_bytes()).hexdigest(),'dependency_inputs':after,'entry_path':str(entry),'entry_sha256':hashlib.sha256(entry.read_bytes()).hexdigest()},indent=2)+'\n');z=subprocess.run([str(p/'panel')],capture_output=True,text=True);print(z.stdout,flush=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
