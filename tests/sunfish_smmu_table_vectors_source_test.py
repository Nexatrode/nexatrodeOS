from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='71a791fff3f44b10c516a0d57421a7bba7ab27db'
def without_vectors(s):
 from sunfish_elf_window_coverage_source_test import without_coverage
 s=without_coverage(s)
 s=re.sub(r'/\* TABLE_VECTORS_BEGIN \*/\n.*?/\* TABLE_VECTORS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# TABLE_VECTORS_BEGIN\n.*?# TABLE_VECTORS_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_default_off_recovers_full_parent(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'],cwd=ROOT)))as archive:
   for entry in archive.getmembers():
    if entry.isfile()and(entry.name.endswith('.rs')or entry.name=='rust/Cargo.toml'):self.assertEqual(without_vectors((ROOT/entry.name).read_text()),archive.extractfile(entry).read().decode(),entry.name)
  for name in ['rust/src/sunfish_smmu_table_vectors.rs','tests/sunfish_smmu_table_vectors_cases.rs','tests/sunfish_smmu_table_vectors_native_cases.rs']:self.assertEqual(without_vectors((ROOT/name).read_text()),'')
 def test_leaf_defaults_and_transport_route_are_preserved(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(graph['sunfish-smmu-table-vectors'],['sunfish-smmu-zero-table-groups']);self.assertEqual(graph['sunfish-elf-table-vectors'],['sunfish-elf-prepared-registers','sunfish-smmu-table-vectors']);self.assertNotIn('sunfish-elf-table-vectors',graph.get('default',[]))
  for name in ['qcom_glink_fifo.rs','qcom_fifo_elf_receipt.rs','qcom_modem_owner.rs','sunfish_mpss_linux_transport_native.rs','sunfish_mpss_live_domain.rs']:
   from sunfish_elf_window_coverage_source_test import without_coverage
   self.assertEqual(without_coverage((ROOT/'rust/src'/name).read_text()).encode(),subprocess.check_output(['git','show',BASE+':rust/src/'+name],cwd=ROOT))
if __name__=='__main__':unittest.main()
