"""Actual selected admission entry, independent glyph oracle, both framebuffers."""
from pathlib import Path
import os,re,json,hashlib,shlex,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_elf_validation_phases_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class Stop(Exception):pass
class Panel(unittest.TestCase):
 def test_selected_elf_admission_domain(self):
  cap={}
  def intercept(args,*a,**kw):
   if args[0]=='rustc':cap.update(args=args,code=next(Path(x)for x in args if str(x).endswith('/panel.rs')).read_text());raise Stop()
   raise AssertionError(args)
  try:
   with patch.object(base.subprocess,'run',intercept):base.Panel('test_selected_elf_validation_phases').test_selected_elf_validation_phases()
  except Stop:pass
  code=cap['code'].split(' let mut scope=sample_model::ElfSampleCosts')[0]
  code=code.replace('struct ModemOwner{','struct ModemOwner{admission:Option<admission_model::AdmissionDomainSummary>,').replace('let mut o=ModemOwner{','let mut o=ModemOwner{admission:None,').replace('impl ModemOwner{','impl ModemOwner{fn elf_admission_domain_summary(&self)->Option<admission_model::AdmissionDomainSummary>{self.admission}')
  view=Path(os.getenv('SUNFISH_ELF_ADMISSION_VIEW',str(ROOT/'rust/src/pixel_mpss_elf_admission_domain.rs'))).resolve()
  defs='use phase_model::RegistryDomainCosts;\n#[path='+json.dumps(str(ROOT/'rust/src/qcom_elf_admission_domain.rs'))+']mod admission_model;\n'
  if view.exists():defs+='#[path='+json.dumps(str(view))+']mod admission_view;\n'
  code=code.replace('fn main(){',defs+'fn main(){')
  glyph=cap['code'][cap['code'].index(' const GLYPHS:'):cap['code'].index(' let n=1080*2340;let physical=')]
  code+=r'''
 r.runtime_started=0;
 let valid=phase_model::RegistryDomainCosts{phases:[11,22,33,44,55,66],spans:[100,23,150],operations:4,bad:false,faults:false,seen:true,finished:true};
 let summary=admission_model::AdmissionDomainSummary{domain:Some(valid),start:Some(10),end:Some(510),calls:[Some([0;4]),Some([1;4])],finished:true,saturated:false,clock_compatible:true,outer:[Some(100),Some(373)]};o.admission=Some(summary);
 let receipt=phase_model::RegistryDomainCosts{phases:[7,13,19,23,29,31],spans:[80,17,90],operations:8,..valid};o.domain=Some(receipt);o.tx=Some(tx_model::ElfTransmitWork{arm_calls:Some([10,20,30,40]),last_rx_calls:Some([12,22,32,42]),..Default::default()});
 for i in 0..8{o.window.as_mut().unwrap().ledger[i]=Some(Admission{at:Some(80+i as u64),sequence:i as u32+1,reason:i as u8,count:2,gates:0x8000+i as u16,entries:[Some(Entry{transaction:3,flags:0xa5,kind:2,remote_intent:0xf1230000+i as u32}),Some(Entry{transaction:4,flags:0x5a,kind:1,remote_intent:0xe2340000+i as u32})]});}o.window.as_mut().unwrap().ledger_omitted=0xabcdef12;
 let draw=|r:&RuntimeDomain,o:&ModemOwner|{d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();d.titles.borrow_mut().clear();r.selected_receipt(&d,o);assert_eq!(d.titles.borrow().last().map(|t|t.as_str()),Some("ELF ADMISSION PHASES"));};let wire=|row,lane|d.wires.borrow().iter().rev().find(|v|v.0==row&&v.1==lane).map(|v|v.2.clone()).unwrap_or_default();draw(&r,&o);
 assert_eq!(values(4),[500,273,227,100,23,150]);assert_eq!(values(5),[1,1,1,1,4,1]);assert_eq!(wire(6,2),[11,22,33,44,55,66]);assert_eq!(values(7),[231,250,19,1,0,0]);assert_eq!(values(8),[10,510,8192,1,1]);
 for i in 0..8{assert_eq!(wire(10+i,2),[80+i as u32,i as u32+1,i as u32,2,0x8000+i as u32]);assert_eq!(wire(10+i,3),[0x3a502,0xf1230000+i as u32,0x45a01,0xe2340000+i as u32]);}
 assert_eq!(wire(18,2),[7,13,19,23,29,31]);assert_eq!(wire(18,3),[8,0,0,1,1,1,1]);assert_eq!(wire(19,2),[80,17,90,122,170,48]);assert_eq!(wire(19,3),[2;4]);
 GLYPH
 let n=1080*2340;let physical=|pixels:&[u32],row:usize,lane:usize,fields:&[u32]|{let y=180+row*72+lane*18;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,2,18,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+18)*1080],expected,"independent full18scanline fields bothframes");}};
 let primary=|pixels:&[u32],row:usize,fields:&[u32]|{let y=180+row*72+27;let text=fields.iter().map(|v|format!("{:08X} ",v)).collect::<String>();let expected=expected_pixels(&text,3,27,row);for b in 0..2{assert_eq!(&pixels[b*n+y*1080..b*n+(y+27)*1080],expected,"independent scale3 fields bothframes");}};
 for row in[2,3,4,5,7,8,9,20,21,22,26,27,28]{primary(&pixels,row,&values(row));}for(row,lane)in[(6,2),(18,2),(18,3),(19,2),(19,3),(23,2),(23,3),(24,2),(24,3),(25,2),(25,3),(28,3)].into_iter().chain((10..18).flat_map(|row|[(row,2),(row,3)])){physical(&pixels,row,lane,&wire(row,lane));}
 physical(&pixels,18,2,&[7,13,19,23,29,31]);physical(&pixels,19,2,&[80,17,90,122,170,48]);physical(&pixels,19,3,&[2;4]);
 let expected=expected_pixels("ELF ADMISSION PHASES",7,72,1);for b in 0..2{assert_eq!(&pixels[b*n+252*1080..b*n+324*1080],expected,"selected title bothframes");}
 if let Ok(path)=std::env::var("SUNFISH_ELF_ADMISSION_PPM"){let mut out=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..n]{out.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(path,out).unwrap();}
 for mode in 0..12{o.admission=Some(summary);let s=o.admission.as_mut().unwrap();match mode{0=>s.finished=false,1=>s.saturated=true,2=>s.clock_compatible=false,3=>s.calls[1]=None,4=>s.calls[1]=Some([2;4]),5=>s.end=None,6=>s.end=Some(1),7=>s.domain.as_mut().unwrap().bad=true,8=>s.domain.as_mut().unwrap().faults=true,9=>s.domain.as_mut().unwrap().phases=[u64::MAX;6],10=>r.hz=0,_=>s.domain.as_mut().unwrap().spans=[u64::MAX;3]}draw(&r,&o);assert_eq!(values(4),[u32::MAX;6],"invalid early numeric mode{mode}");assert_eq!(wire(6,2),[u32::MAX;6]);assert_eq!(values(5)[5],0);primary(&pixels,4,&[u32::MAX;6]);physical(&pixels,6,2,&[u32::MAX;6]);r.hz=1000000;draw(&r,&o);assert_eq!(wire(18,2),[7,13,19,23,29,31],"invalid early capture must not suppress independent receipt costs");physical(&pixels,18,2,&[7,13,19,23,29,31]);}
 o.admission=Some(summary);for mode in 0..5{o.domain=Some(receipt);match mode{0=>o.domain=None,1=>o.domain.as_mut().unwrap().bad=true,2=>o.domain.as_mut().unwrap().faults=true,3=>o.domain.as_mut().unwrap().operations=7,_=>o.domain.as_mut().unwrap().finished=false}draw(&r,&o);assert_eq!(wire(18,2),[u32::MAX;6]);assert_eq!(values(4),[500,273,227,100,23,150]);assert_eq!(wire(6,2),[11,22,33,44,55,66]);physical(&pixels,6,2,&[11,22,33,44,55,66]);}o.domain=Some(receipt);
 o.admission=None;draw(&r,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(values(5),[u32::MAX;6]);assert_eq!(wire(6,2),[u32::MAX;6]);
 let mut z=summary;z.outer=[Some(0);2];z.start=Some(0);z.end=Some(0);z.domain.as_mut().unwrap().phases=[0;6];z.domain.as_mut().unwrap().spans=[0;3];o.admission=Some(z);draw(&r,&o);assert_eq!(values(4),[0;6]);assert_eq!(wire(6,2),[0;6]);assert_eq!(values(5)[5],1);
 let mut high=summary;high.domain.as_mut().unwrap().phases=[0xf1234567,0,0,0,0,0];high.domain.as_mut().unwrap().spans=[0xf1234567,0,0];high.outer=[Some(10),Some(0xf1234567+10)];high.end=Some(0xf1234567+10);o.admission=Some(high);draw(&r,&o);assert_eq!(values(4),[0xf1234567,0xf1234567,0,0xf1234567,0,0]);physical(&pixels,6,2,&[0xf1234567,0,0,0,0,0]);
 o.admission=Some(summary);draw(&r,&o);let clean=pixels.to_vec();for b in 0..2{for row in 2..29{pixels[b*n+(180+row*72)*1080..b*n+(180+(row+1)*72)*1080].fill(0x00ff0000);}}draw(&r,&o);assert_eq!(clean,pixels,"every reused row clears old caller glyphs in bothframes");assert_eq!(&pixels[..n],&pixels[n..]);println!("ELF admission phases/window/counters/8gates/unknowns/redraw/title bothframes passed");
}
'''.replace(' GLYPH',glyph)
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(os.getenv('SUNFISH_ELF_ADMISSION_CAPTURE',tmp)).resolve();p.mkdir(parents=True,exist_ok=True);f=p/'panel.rs';f.write_text(code);args=cap['args'].copy();old=Path(next(x for x in args if str(x).endswith('/panel.rs'))).parent;args=[a.replace(str(old),str(p))for a in args];args[args.index('-o')+1]=str(p/'panel')
   while '--emit'in args:
    i=args.index('--emit');del args[i:i+2]
   args+=['--cfg','feature="sunfish-elf-admission-domain-phases"','--cfg','feature="sunfish-elf-zero-table-groups"','--emit',f'link,dep-info={p/"panel.d"}']
   def inputs(dep):return{str(f):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted({Path(x).resolve()for x in shlex.split(dep.read_text().splitlines()[0].split(': ',1)[1])})}
   pre=args.copy();pre[pre.index('--emit')+1]=f'dep-info={p/"panel-pre.d"}';z=subprocess.run(pre,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);before=inputs(p/'panel-pre.d');z=subprocess.run(args,capture_output=True,text=True);self.assertEqual(z.returncode,0,z.stderr);after=inputs(p/'panel.d');self.assertEqual(before,after);(p/'compiled-source.json').write_text(json.dumps({'path':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'compiler_args':args,'binary_sha256':hashlib.sha256((p/'panel').read_bytes()).hexdigest(),'dependency_inputs':after},indent=2)+'\n');z=subprocess.run([str(p/'panel')],capture_output=True,text=True);print(z.stdout,flush=True);self.assertEqual(z.returncode,0,z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
