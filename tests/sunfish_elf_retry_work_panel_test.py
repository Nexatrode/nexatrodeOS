"""Selected runtime view with independent glyph oracle on both framebuffers."""
from pathlib import Path
import os,subprocess,json,hashlib,shlex,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_admission_domain_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_actual_retry_work_panel(self):
  cap={}
  def intercept(args,*a,**kw):
   if args[0]=='rustc':cap.update(args=args,code=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text());raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(base.subprocess,'run',intercept):base.Panel('test_selected_elf_admission_domain').test_selected_elf_admission_domain()
  except Stop:pass
  src=cap['code'];code=src[:src.index('\n\n o.trace.elf_exchange=')]
  code=code.replace('struct ModemOwner{','struct ModemOwner{retry:Option<retry_model::RetryWork>,queue:Option<queue_model::QueuedWork>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{retry:None,queue:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_retry_work(&self)->Option<&retry_model::RetryWork>{self.retry.as_ref()}fn elf_queued_work(&self)->Option<&queue_model::QueuedWork>{self.queue.as_ref()}')
  for mod,file in [('retry_model','qcom_elf_retry_work.rs'),('queue_model','qcom_elf_queued_work.rs')]:code=code.replace('fn main(){','#[path='+json.dumps(str(ROOT/'rust/src'/file))+']mod '+mod+';\nfn main(){',1)
  glyph=src[src.index(' const GLYPHS:'):src.index(' let n=1080*2340;let physical=')]
  code+=r'''
 r.runtime_started=0;
 let valid=phase_model::RegistryDomainCosts{phases:[11,22,33,44,55,66],spans:[100,23,150],operations:80,bad:false,faults:false,seen:true,finished:true};
 let summary=admission_model::AdmissionDomainSummary{domain:Some(valid),start:Some(10),end:Some(510),calls:[Some([0;4]),Some([8,16,24,32])],finished:true,saturated:false,clock_compatible:true,outer:[Some(100),Some(373)]};o.admission=Some(summary);
 let receipt=phase_model::RegistryDomainCosts{phases:[7,13,19,23,29,31],spans:[80,17,90],operations:8,..valid};o.domain=Some(receipt);o.tx=Some(tx_model::ElfTransmitWork{arm_calls:Some([0;4]),last_rx_calls:Some([2;4]),window_calls:[Some([0;4]),Some([2;4])],..Default::default()});
 let mut retry=retry_model::RetryWork::default();for i in 1..=8{retry.record(retry_model::Attempt{sequence:i,at:Some(10+u64::from(i)*50),reason:if i==8{0}else{1},gates:(0x10+i)as u16,calls:Some([i,i*2,i*3,i*4]),checked:Some(u64::from(i)*32+17)});}
 for i in 0..8{o.window.as_mut().unwrap().ledger[i]=Some(Admission{at:Some(60+i as u64*50),sequence:i as u32+1,reason:1,count:2,gates:0x11+i as u16,entries:[Some(Entry{transaction:3+i as u16,flags:0x3b,kind:4,remote_intent:0xf1230000+i as u32}),Some(Entry{transaction:4+i as u16,flags:0x28,kind:4,remote_intent:0xe2340000+i as u32})]});}
 let before=retry_model::Counters{all:Some([0;4]),profile:Some([0;4])};let after=retry_model::Counters{all:Some([1,2,3,4]),profile:Some([0;4])};retry.revalidate(0,before,after,[0xf1234567,44],false);retry.revalidate(1,before,after,[0xe2345678,55],true);o.retry=Some(retry);
 let mut q=queue_model::QueuedWork::begin(Some(510),queue_model::Snapshot{all:Some([0;4]),profile:Some([0;4]),ticks:Some([0;4])},true);q.finish(Some(610),queue_model::Snapshot{all:Some([2,3,4,5]),profile:Some([1;4]),ticks:Some([7,11,13,17])},true);o.queue=Some(q);
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|s|s.as_str()),Some("ELF RETRY AND REVALIDATE"));};
 let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(values(4),[500,273,227,80,8,0]);assert_eq!(values(6),[1,0,10,0,10]);assert_eq!(values(7),[1,1,10,0,10]);assert_eq!(values(16),[2,3,4,5]);assert_eq!(wire(16,3),[1,1,1,1,1,2,3,4]);assert_eq!(values(17),[510,610,1,1,0,0]);assert_eq!(values(18),[u32::MAX;3]);assert_eq!(values(19)[0],1);assert_eq!(wire(21,2),[7,13,19,23,29,31]);
 for i in 0..8{assert_eq!(wire(8+i,2),[i as u32+1,60+i as u32*50,u32::from(i!=7),0x11+i as u32,if i==0{49}else{32},10,1,2]);assert_eq!(wire(8+i,3),[3,4,(i as u32+1)*10,(i as u32+1)*32+17,((i as u32+3)<<16)|0x3b04,0xf1230000+i as u32,((i as u32+4)<<16)|0x2804,0xe2340000+i as u32]);}
 GLYPH
 let n=1080*2340;let physical=|pixels:&[u32],row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+18)*1080],expected,"bothframe full wire lane");}};
 let primary=|pixels:&[u32],row:usize,fields:&[u32]|{let y=180+row*72+27;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,3,27,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+27)*1080],expected,"bothframe full primary row");}};
 for row in[2,3,4,6,7,16,17,18,19,20,23,26,27,28]{primary(&pixels,row,&values(row));}for(row,lane)in(8..16).flat_map(|r|[(r,2),(r,3)]).chain([(5,2),(5,3),(6,3),(7,3),(16,3),(19,3),(21,2),(22,2),(24,2),(24,3),(25,2),(25,3),(28,3)]){physical(&pixels,row,lane,&wire(row,lane));}
 let expected=expected_pixels("ELF RETRY AND REVALIDATE",7,72,1);for b in 0..2{assert_eq!(&pixels[b*n+252*1080..b*n+324*1080],expected);}
 if let Ok(path)=std::env::var("SUNFISH_RETRY_WORK_PPM"){let mut out=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{out.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(path,out).unwrap();}
 for mode in 0..6{o.domain=Some(receipt);match mode{0=>o.domain=None,1=>{let d=o.domain.as_mut().unwrap();d.phases=[3,0,0,0,0,0];d.spans=[1,0,1];},2=>o.domain.as_mut().unwrap().operations=7,3=>{let d=o.domain.as_mut().unwrap();d.phases=[0x40000000;6];d.spans=[0xf0000000,0,0xf0000000];},4=>o.domain.as_mut().unwrap().spans=[u64::MAX,0,0],_=>o.domain.as_mut().unwrap().faults=true}draw(&r,&o);assert_eq!(wire(21,2),[u32::MAX;6]);physical(&pixels,21,2,&[u32::MAX;6]);assert_eq!(values(4),[500,273,227,80,8,0],"receipt invalidity must not hide valid admission");}o.domain=Some(receipt);
 let mut capped=retry;capped.rows[6].as_mut().unwrap().calls=None;capped.rows[7].as_mut().unwrap().calls=None;o.retry=Some(capped);draw(&r,&o);for row in[14,15]{assert_eq!(&wire(row,2)[5..],&[u32::MAX;3]);assert_eq!(&wire(row,3)[..4],&[u32::MAX;4]);physical(&pixels,row,2,&wire(row,2));physical(&pixels,row,3,&wire(row,3));}o.retry=Some(retry);draw(&r,&o);
 for mode in 0..5{o.retry=Some(retry);o.admission=Some(summary);match mode{0=>o.retry=None,1=>o.admission.as_mut().unwrap().clock_compatible=false,2=>o.retry.as_mut().unwrap().rows[7].as_mut().unwrap().checked=None,3=>o.retry.as_mut().unwrap().rows[7].as_mut().unwrap().calls=None,_=>r.hz=0}draw(&r,&o);assert_eq!(wire(8,2)[4],u32::MAX);physical(&pixels,8,2,&wire(8,2));}r.hz=1000000;o.retry=Some(retry);o.admission=Some(summary);
 let mut sparse=retry;sparse.rows[2..].fill(None);sparse.count=2;o.retry=Some(sparse);draw(&r,&o);assert_eq!(wire(10,2),[u32::MAX;8]);physical(&pixels,10,2,&[u32::MAX;8]);physical(&pixels,10,3,&[u32::MAX;8]);o.retry=Some(retry);draw(&r,&o);
 let mut overflow=retry_model::RetryWork::default();for i in 1..=12{overflow.record(retry_model::Attempt{sequence:i,at:Some(i as u64),reason:1,gates:i as u16,calls:Some([i;4]),checked:Some(i as u64)});}o.retry=Some(overflow);draw(&r,&o);assert_eq!(values(4)[4..],[12,4]);for(i,seq)in[1,2,3,4,9,10,11,12].into_iter().enumerate(){assert_eq!(wire(8+i,2)[0],seq);physical(&pixels,8+i,2,&wire(8+i,2));}o.retry=Some(retry);draw(&r,&o);
 let clean=pixels.to_vec();for b in 0..2{for row in 2..29{pixels[b*n+(180+row*72)*1080..b*n+(180+(row+1)*72)*1080].fill(0x00ff0000);}}draw(&r,&o);assert_eq!(clean,pixels);assert_eq!(&pixels[..n],&pixels[n..]);println!("retry8/counters/revalidation/unknowns/title/redraw bothframes passed");
}
'''.replace(' GLYPH',glyph)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_RETRY_WORK_PANEL_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'panel.rs';f.write_text(code);args=cap['args'];old=Path(next(x for x in args if str(x).endswith('/panel.rs'))).parent;args=[x.replace(str(old),str(p))for x in args];args[args.index('-o')+1]=str(p/'panel');args+=['--cfg','feature="sunfish-elf-retry-work"','--cfg','feature="sunfish-elf-queued-work"','--cfg','feature="sunfish-elf-window-coverage"'];args[args.index('--emit')+1]=f'link,dep-info={p/"panel.d"}';z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);deps={str(q):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted({Path(x).resolve()for x in shlex.split((p/'panel.d').read_text().splitlines()[0].split(': ',1)[1])})};(p/'compiled-source.json').write_text(json.dumps({'compiler_args':args,'binary_sha256':hashlib.sha256((p/'panel').read_bytes()).hexdigest(),'dependency_inputs':deps},indent=2)+'\n');z=subprocess.run([str(p/'panel')],capture_output=True,text=True);print(z.stdout,flush=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
