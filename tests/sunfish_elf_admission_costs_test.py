"""The selected admission view must retain reconciled attempt costs and unknowns."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_elf_admission_receipt_panel_test as base
import sunfish_smem_halfwords_test as halfwords
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
class AdmissionCosts(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_parent_scope_and_feature(self):
  p=ROOT/'.wifi/releases/native-elf-inline-admission-v1'
  self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'3b9f915723fd5e520ab1d10ac35bffaa622d1ce6cc4ef285c8ba9314281c3d4c')
  for name,h in json.loads((p/'manifest.json').read_text())['source_inputs'].items():
   if '/rust/'not in name:continue
   b=Path(name).read_bytes()
   if b'STORAGE_STEP_BOUNDARIES_BEGIN'in b or b'STORAGE_REPLY_TURN_BEGIN'in b or b'STORAGE_REPLY_FOLLOWUP_BEGIN'in b or b'ELF_WAIT_STARTUP_BEGIN'in b or b'REGISTRY_GRANT_HEADERS_BEGIN'in b:
    from sunfish_elf_publication_receipt_source_test import without_step_boundaries
    b=without_step_boundaries(b.decode()).encode()
   if b'AUTH_STARTUP_GAP_BEGIN'in b:
    from sunfish_elf_publication_receipt_source_test import without_auth_startup
    b=without_auth_startup(b.decode()).encode()
   if name.endswith(('Cargo.toml','pixel_mpss_elf_retry_work.rs')):
    s=b.decode();s=re.sub(r'/\* ADMISSION_COST_VIEW_BEGIN \*/\n.*?/\* ADMISSION_COST_VIEW_END \*/\n','',s,flags=re.S);s=re.sub(r'# ADMISSION_COST_VIEW_BEGIN\n.*?# ADMISSION_COST_VIEW_END\n','',s,flags=re.S);b=s.encode()
   self.assertEqual(hashlib.sha256(b).hexdigest(),h,name)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']
  self.assertEqual(g.get('sunfish-elf-admission-costs'),['sunfish-elf-inline-admission']);self.assertNotIn('sunfish-elf-admission-costs',g.get('default',[]))
 def test_selected_attempt_costs_physical_rows_and_fault_unknowns(self):
  captured={}
  def capture(args,**kw):
   f=next(Path(a)for a in args if str(a).endswith('/panel.rs'));captured.update(args=args,code=f.read_text());raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):base.AdmissionReceipt('test_selected_panel').test_selected_panel()
  code=captured['code'].replace('ELF ADMIT AND CHECKS','ELF ADMISSION COSTS')
  # If the older view wins, none of the validated attempt-cost fields is shown.
  code=code.replace('fn main(){','impl RuntimeDomain{fn show_elf_admission_control(&self,_:&Display,_:&ModemOwner){panic!("older admission view hid attempt costs");}}\nfn main(){',1)
  checks=r'''
        assert_eq!(values(4),[500,273,227,80,8,0]);
        assert_eq!(wire(5,2),[11,22,33,44,55,66]);assert_eq!(wire(5,3),[8,16,24,32]);
        for i in 0..8{assert_eq!(wire(8+i,2),[i as u32+1,60+i as u32*50,u32::from(i!=7),0x11+i as u32,if i==0{49}else{32},10,1,2]);assert_eq!(&wire(8+i,3)[..4],&[3,4,(i as u32+1)*10,(i as u32+1)*32+17]);physical(&pixels,8+i,2,&wire(8+i,2));physical(&pixels,8+i,3,&wire(8+i,3));}
        physical(&pixels,5,2,&[11,22,33,44,55,66]);physical(&pixels,5,3,&[8,16,24,32]);
        let admission_saved=o.admission;
        for mode in 0..5{o.admission=admission_saved;match mode{0=>o.admission=None,1=>o.admission.as_mut().unwrap().domain.as_mut().unwrap().faults=true,2=>o.admission.as_mut().unwrap().clock_compatible=false,3=>o.admission.as_mut().unwrap().calls[1]=Some([u32::MAX;4]),_=>r.hz=0}draw(&r,&o);assert_eq!(&values(4)[..3],&[u32::MAX;3]);assert_eq!(wire(5,2),[u32::MAX;6]);assert_eq!(wire(8,2)[4],u32::MAX);physical(&pixels,5,2,&[u32::MAX;6]);}r.hz=1000000;o.admission=admission_saved;draw(&r,&o);
'''
  mark='        o.ef = Some(ElfFifo {';self.assertEqual(code.count(mark),1);code=code.replace(mark,checks+mark)
  flags=[a for i,a in enumerate(captured['args'])if i>0 and captured['args'][i-1]=='--cfg'];flags=[a for f in flags for a in ['--cfg',f]]+['--cfg','feature="sunfish-elf-inline-admission"','--cfg','feature="sunfish-elf-admission-costs"']
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_ADMISSION_COSTS_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):self.compile_run(code,'panel',flags)
if __name__=='__main__':unittest.main()
