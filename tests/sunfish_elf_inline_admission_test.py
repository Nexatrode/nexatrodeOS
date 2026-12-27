"""Selected diagnostic route must expose admission gates without changing protocol code."""
from pathlib import Path
import hashlib,json,os,re,tempfile,tomllib,unittest
from unittest.mock import patch
import sunfish_elf_ack_handoff_panel_test as base
import sunfish_smem_halfwords_test as halfwords
ROOT=Path(__file__).resolve().parents[1]
class Captured(Exception):pass
class InlineAdmission(unittest.TestCase):
 compile_run=halfwords.Halfwords.compile_run
 def test_parent_scope_and_feature(self):
  p=ROOT/'.wifi/releases/native-elf-snapshot64-inline-v1'
  self.assertEqual(hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest(),'45d75c20bf8eb8b2b9fbba4eeda2c306b40796cfe9a81d0e6954cee0167fcba5')
  m=json.loads((p/'manifest.json').read_text())
  for path,expected in m['source_inputs'].items():
   if '/rust/'not in path:continue
   b=Path(path).read_bytes()
   if b'STORAGE_STEP_BOUNDARIES_BEGIN'in b or b'STORAGE_REPLY_TURN_BEGIN'in b or b'STORAGE_REPLY_FOLLOWUP_BEGIN'in b or b'ELF_WAIT_STARTUP_BEGIN'in b or b'REGISTRY_GRANT_HEADERS_BEGIN'in b:
    from sunfish_elf_publication_receipt_source_test import without_step_boundaries
    b=without_step_boundaries(b.decode()).encode()
   if b'AUTH_STARTUP_GAP_BEGIN'in b:
    from sunfish_elf_publication_receipt_source_test import without_auth_startup
    b=without_auth_startup(b.decode()).encode()
   if path.endswith(('Cargo.toml','pixel_mpss_elf_retry_work.rs')):s=b.decode()
   else:
    self.assertEqual(hashlib.sha256(b).hexdigest(),expected,path);continue
   from sunfish_elf_publication_receipt_source_test import without_admission_costs
   s=without_admission_costs(s)
   if path.endswith('Cargo.toml'):s=re.sub(r'# INLINE_ADMISSION_BEGIN\n.*?# INLINE_ADMISSION_END\n','',s,flags=re.S)
   elif path.endswith('pixel_mpss_elf_retry_work.rs'):s=re.sub(r'/\* INLINE_ADMISSION_BEGIN \*/\n.*?/\* INLINE_ADMISSION_END \*/\n','',s,flags=re.S)
   self.assertEqual(hashlib.sha256(s.encode()).hexdigest(),expected,path)
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']
  self.assertEqual(g.get('sunfish-elf-inline-admission'),['sunfish-snapshot64-inline','sunfish-elf-control-sites'])
  self.assertNotIn('sunfish-elf-inline-admission',g.get('default',[]))
 def test_selected_route_retains_actual_ack_gates_and_physical_rows(self):
  captured={}
  def capture(args,**kw):
   f=next(Path(a)for a in args if str(a).endswith('/panel.rs'));captured.update(args=args,code=f.read_text());raise Captured()
  with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):base.Handoff('test_exact_handoff_evidence').test_exact_handoff_evidence()
  # A wrong route loses the actual admission, ACK, FIFO and unknown-clock rows.
  code=captured['code'].replace('r.show_elf_admission_control(&d,o);','r.show_elf_admission_domain(&d,o);assert_eq!(d.titles.borrow().last().map(|v|v.as_str()),Some("ELF INLINE ADMISSION"));')
  flags=[a for i,a in enumerate(captured['args'])if i>0 and captured['args'][i-1]=='--cfg']
  flags=[a for f in flags for a in ['--cfg',f]]+['--cfg','feature="sunfish-elf-inline-admission"']
  with tempfile.TemporaryDirectory()as temp:
   root=Path(os.getenv('SUNFISH_INLINE_ADMISSION_CAPTURE',temp)).resolve();root.mkdir(parents=True,exist_ok=True)
   with patch.dict(os.environ,{'SUNFISH_SMEM_HALFWORDS_CAPTURE':str(root)}):self.compile_run(code,'panel',flags)
if __name__=='__main__':unittest.main()
