from pathlib import Path
import re,subprocess,tarfile,io,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='cc9e87348113a9192d4335480a048960ad83ddf7'
def without_retry(s):
 from sunfish_elf_publication_receipt_source_test import without_publication_receipt
 s=without_publication_receipt(s)
 s=re.sub(r'/\* ELF_RETRY_WORK_BEGIN \*/\n.*?/\* ELF_RETRY_WORK_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_RETRY_WORK_BEGIN\n.*?# ELF_RETRY_WORK_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_exact_parent_recovery(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(without_retry((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_leaf_and_no_native_or_protocol_change(self):
  from sunfish_elf_publication_receipt_source_test import without_operation_phases
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-elf-retry-work'],['sunfish-elf-queued-work']);self.assertNotIn('sunfish-elf-retry-work',g.get('default',[]))
  for n in ['sunfish_smmu_native.rs','sunfish_mpss_linux_transport_native.rs','sunfish_mpss_live_domain.rs','qcom_glink_qmi.rs']:
   self.assertEqual(without_operation_phases((ROOT/'rust/src'/n).read_text()).encode(),subprocess.check_output(['git','show',BASE+':rust/src/'+n]))
if __name__=='__main__':unittest.main()
