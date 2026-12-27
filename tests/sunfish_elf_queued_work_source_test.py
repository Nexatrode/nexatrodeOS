from pathlib import Path
import re,io,tarfile,subprocess,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='f028124d6ef28bc352f3e3dbb751086a3183d6db'
def without_queue(s):
 from sunfish_elf_retry_work_source_test import without_retry
 s=without_retry(s)
 s=re.sub(r'/\* ELF_QUEUED_WORK_BEGIN \*/\n.*?/\* ELF_QUEUED_WORK_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_QUEUED_WORK_BEGIN\n.*?# ELF_QUEUED_WORK_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_parent_restoration(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(without_queue((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_leaf_and_no_native_change(self):
  from sunfish_elf_publication_receipt_source_test import without_operation_phases
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-elf-queued-work'],['sunfish-elf-window-coverage']);self.assertNotIn('sunfish-elf-queued-work',g.get('default',[]))
  for f in ['sunfish_smmu_native.rs','sunfish_mpss_linux_transport_native.rs','sunfish_mpss_live_domain.rs']:self.assertEqual(without_operation_phases((ROOT/'rust/src'/f).read_text()).encode(),subprocess.check_output(['git','show',BASE+':rust/src/'+f]))
if __name__=='__main__':unittest.main()
