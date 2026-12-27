"""Current selected view must expose measured storage work, not another admission view."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_storage_costs_panel_test as base
import sunfish_smem_halfwords_test as halfwords
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
def without_storage_work(s):
 from sunfish_elf_publication_receipt_source_test import without_step_boundaries
 s=without_step_boundaries(s)
 s=re.sub(r'/\* STARTUP_STORAGE_WORK_BEGIN \*/\n.*?/\* STARTUP_STORAGE_WORK_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STARTUP_STORAGE_WORK_BEGIN\n.*?# STARTUP_STORAGE_WORK_END\n','',s,flags=re.S)
class StorageWork(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_parent_and_default_off(self):
  p=ROOT/'.wifi/releases/native-startup-prequeue-v1';self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'6d72e3281163c120404006a3e6987a38e1b56e8ec8ae2e2d1ac4afee6dde7f0d')
  for path,h in json.loads((p/'manifest.json').read_text())['source_inputs'].items():
   if '/rust/'not in path:continue
   b=Path(path).read_bytes()
   if b'STARTUP_STORAGE_WORK_BEGIN'in b or b'STORAGE_STEP_BOUNDARIES_BEGIN'in b or b'STORAGE_REPLY_TURN_BEGIN'in b or b'STORAGE_REPLY_FOLLOWUP_BEGIN'in b or b'ELF_WAIT_STARTUP_BEGIN'in b or b'REGISTRY_GRANT_HEADERS_BEGIN'in b:b=without_storage_work(b.decode()).encode()
   self.assertEqual(hashlib.sha256(b).hexdigest(),h,path)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g.get('sunfish-startup-storage-work'),['sunfish-startup-prequeue']);self.assertNotIn('sunfish-startup-storage-work',g.get('default',[]))
 def test_selected_costs_and_unknowns_with_actual_renderer(self):
  cap={}
  def capture(args,*a,**kw):
   f=next(Path(a)for a in args if str(a).endswith('/panel.rs'));cap.update(code=f.read_text(),args=args);raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):base.Panel('test_physical_costs_and_admission').test_physical_costs_and_admission()
  s=(ROOT/'rust/src/pixel_mpss_elf_retry_work.rs').read_text();route=s.split('pub(super)fn show_elf_retry_work(&self,d:&Display,owner:&ModemOwner){',1)[1].split('/* AUTH_STARTUP_GAP_BEGIN */',1)[0]
  code=cap['code'].replace('STORAGE COSTS AND ELF','STARTUP STORAGE COSTS').replace('.show_storage_costs(','.show_selected(')
  code+='\nimpl RuntimeDomain{fn show_selected(&self,d:&Display,owner:&ModemOwner){'+route+'}fn show_startup_prequeue(&self,_:&Display,_:&ModemOwner){panic!("prior view hid the measured storage costs");}}\n'
  flags=[a for i,a in enumerate(cap['args'])if i>0 and cap['args'][i-1]=='--cfg'];flags=[a for f in flags for a in ['--cfg',f]]+['--cfg','feature="sunfish-startup-prequeue"','--cfg','feature="sunfish-startup-storage-work"']
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_STORAGE_WORK_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):self.compile_run(code,'panel',flags)
if __name__=='__main__':unittest.main()
