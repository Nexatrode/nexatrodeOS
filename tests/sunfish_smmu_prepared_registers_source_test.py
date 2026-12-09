from pathlib import Path
import io,re,subprocess,tarfile,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='6af33f089d2c309736afbd891635fed0ce1b4fea'
def without_prepared(s):
 from sunfish_smmu_table_vectors_source_test import without_vectors
 s=without_vectors(s)
 s=re.sub(r'/\* PREPARED_REGISTERS_BEGIN \*/\n.*?/\* PREPARED_REGISTERS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# PREPARED_REGISTERS_BEGIN\n.*?# PREPARED_REGISTERS_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_default_off_exact_parent(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'],cwd=ROOT)))as archive:
   for entry in archive.getmembers():
    if entry.isfile()and(entry.name.endswith('.rs')or entry.name=='rust/Cargo.toml'):self.assertEqual(without_prepared((ROOT/entry.name).read_text()),archive.extractfile(entry).read().decode(),entry.name)
  for name in ['rust/src/sunfish_smmu_prepared_registers.rs','tests/sunfish_smmu_prepared_registers_cases.rs','tests/sunfish_smmu_prepared_native_cases.rs']:self.assertEqual(without_prepared((ROOT/name).read_text()),'')
 def test_leaf_and_plan_has_no_external_mutator(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(graph['sunfish-smmu-prepared-registers'],[]);self.assertEqual(graph['sunfish-elf-prepared-registers'],['sunfish-elf-receipt-operations','sunfish-smmu-prepared-registers']);self.assertNotIn('sunfish-elf-prepared-registers',graph.get('default',[]))
  native=(ROOT/'rust/src/sunfish_smmu_native.rs').read_text();self.assertEqual(native.count('self.plan = Some(*plan);'),1);self.assertNotIn('self.plan.as_mut()',native)
 def test_transport_and_operation_boundaries_unchanged(self):
  for name in ['qcom_glink_fifo.rs','qcom_fifo_elf_receipt.rs','qcom_modem_owner.rs','sunfish_mpss_linux_transport_native.rs','sunfish_mpss_live_domain.rs','sunfish_smmu_zero_table_groups.rs']:
   from sunfish_smmu_table_vectors_source_test import without_vectors
   self.assertEqual(without_vectors((ROOT/'rust/src'/name).read_text()).encode(),subprocess.check_output(['git','show',BASE+':rust/src/'+name],cwd=ROOT))
if __name__=='__main__':unittest.main()
