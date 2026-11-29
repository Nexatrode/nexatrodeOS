"""Actual ledger renderer: all retained attempts, full opaque IDs and phase clocks."""
from pathlib import Path
import ast,json,os,subprocess,tempfile,unittest
import sunfish_elf_release_fifo_panel_test as base
ROOT=Path(__file__).resolve().parents[1]
class AdmissionLedgerPanel(unittest.TestCase):
 def test_actual_admission_ledger_overlay(self):
  tree=ast.parse((ROOT/'tests/sunfish_elf_release_fifo_panel_test.py').read_text());method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='test_actual_release_fifo_overlay');prefix=[]
  for n in method.body:
   if isinstance(n,ast.With):break
   prefix.append(n)
  ns={};exec(compile(ast.fix_missing_locations(ast.Module(body=prefix,type_ignores=[])),'release-fixture','exec'),base.__dict__,ns);code=ns['code'];code=code[:code.index('\n let a=Token')]
  code=code.replace('struct Window{','struct Window{ledger:[Option<Admission>;8],ledger_omitted:u32,').replace('let window=Window{','let window=Window{ledger:[None;8],ledger_omitted:0,')
  code=code.replace('pub mod qcom_glink_qmi{','pub mod qcom_glink_qmi{pub type ElfWindowEntry=crate::Entry;')
  source=os.getenv('SUNFISH_ELF_ADMISSION_LEDGER_SOURCE',str(ROOT/'rust/src/pixel_mpss_elf_admission_ledger.rs'))
  code=code.replace('fn main(){','#[path='+json.dumps(source)+']mod admission_ledger;\nfn main(){')
  code+=r'''
 for i in 0..8{let a=Admission{at:Some(160+i as u64*3),sequence:2+i as u32*2,reason:if i==7{0}else{1+i as u8%4},count:2,gates:0x1900+i as u16,entries:[Some(Entry{transaction:0x10+i as u16,flags:0x30+i as u8,kind:4,remote_intent:0xf0000000+i as u32}),Some(Entry{transaction:0x40+i as u16,flags:0x70+i as u8,kind:7,remote_intent:0xe0000000+i as u32})]};o.window.as_mut().unwrap().ledger[i]=Some(a);}
 o.window.as_mut().unwrap().ledger_omitted=5;o.window.as_mut().unwrap().attempts=13;d.rows.borrow_mut().clear();r.show_elf_admission_ledger(&d,&o);
 assert_eq!(values(3),[20,90,110,120]);assert_eq!(values(4),[30,35,40,10,5,5]);assert_eq!(values(5),[40,45,76,80,65,100]);assert_eq!(values(6),[u32::MAX;6]);assert_eq!(values(9),[13,5,3,0,3,31]);
 for i in 0..8{let a=o.window.as_ref().unwrap().ledger[i].unwrap();assert_eq!(values(10+i*2),[60+i as u32*3,2+i as u32*2,a.reason as u32,2,0x1900+i as u32]);assert_eq!(values(11+i*2),[((0x10+i as u32)<<16)|((0x30+i as u32)<<8)|4,0xf0000000+i as u32,((0x40+i as u32)<<16)|((0x70+i as u32)<<8)|7,0xe0000000+i as u32]);}
 assert_eq!(values(28),[15,u32::MAX,20,0,112,118]);assert_eq!(values(27),[1,0x7fffffff,0,0,4,1]);assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);
 if let Ok(p)=std::env::var("SUNFISH_ELF_ADMISSION_LEDGER_PPM"){let mut b=b"P6\n1080 2340\n255\n".to_vec();for v in &pixels[..1080*2340]{b.extend([(v>>16)as u8,(v>>8)as u8,*v as u8]);}std::fs::write(p,b).unwrap();}
 r.hz=0;r.show_elf_admission_ledger(&d,&o);assert_eq!(values(4),[u32::MAX;6]);assert_eq!(values(10),[u32::MAX,2,1,2,0x1900]);
 r.hz=1000000;o.window.as_mut().unwrap().ledger[3]=None;r.show_elf_admission_ledger(&d,&o);assert_eq!(values(16),[u32::MAX;5]);assert_eq!(values(17),[u32::MAX;4]);
 o.window=None;o.trace.elf=None;r.show_elf_admission_ledger(&d,&o);assert_eq!(values(9),[0,0,0,0,u32::MAX,0]);for i in 0..8{assert_eq!(values(10+i*2),[u32::MAX;5]);assert_eq!(values(11+i*2),[u32::MAX;4]);}assert_eq!(&pixels[..1080*2340],&pixels[1080*2340..]);println!("All eight admission snapshots, exact owner fields and full-width IDs, phase clocks, omissions, absence and both physical buffers passed");
}
'''
  with tempfile.TemporaryDirectory()as tmp:
   p=Path(tmp);(p/'panel.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--cfg','feature="sunfish-elf-first-slot-turn"','--cfg','feature="sunfish-registry-tx3-wire-headers"','--cfg','feature="sunfish-ipa-registration-reply-headers"','--cfg','feature="sunfish-wrq-post-return-callers"','-Adead_code',str(p/'panel.rs'),'-o',str(p/'panel')],check=True);subprocess.run([str(p/'panel')],check=True)
if __name__=='__main__':unittest.main()
