from pathlib import Path
import re,subprocess,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='a54c263734410f50226d7b1c2e9cc438ff7f3d9e'
class Source(unittest.TestCase):
 def test_default_off_and_transport_unchanged(self):
  names=['rust/Cargo.toml','rust/src/pixel_mpss_elf_checked_sample_costs.rs','rust/src/pixel_mpss_elf_validation_phases.rs']
  for name in names:
   from sunfish_smmu_prepared_registers_source_test import without_prepared
   now=without_prepared((ROOT/name).read_text());old=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT,text=True)
   if name.endswith('Cargo.toml'):now=re.sub(r'# RECEIPT_OPERATIONS_BEGIN\n.*?# RECEIPT_OPERATIONS_END\n','',now,flags=re.S)
   else:now=re.sub(r'/\* RECEIPT_OPERATIONS_BEGIN \*/\n.*?/\* RECEIPT_OPERATIONS_END \*/\n','',now,flags=re.S)
   self.assertEqual(now,old,name)
  for name in ['qcom_glink_fifo.rs','qcom_fifo_elf_receipt.rs','qcom_elf_sample_costs.rs','qcom_elf_checked_costs.rs','qcom_modem_owner.rs','sunfish_mpss_linux_transport_native.rs','sunfish_smmu.rs']:
   from sunfish_elf_window_coverage_source_test import without_coverage
   self.assertEqual(without_coverage((ROOT/'rust/src'/name).read_text()).encode(),subprocess.check_output(['git','show',BASE+':rust/src/'+name],cwd=ROOT))
 def test_added_modules_vanish(self):
  from sunfish_elf_admission_domain_source_test import inverse
  for name in ['rust/src/qcom_elf_receipt_operations.rs','tests/sunfish_elf_receipt_operations_cases.rs']:self.assertEqual(inverse((ROOT/name).read_text()),'')
 def test_leaf(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(graph['sunfish-elf-receipt-operations'],['sunfish-elf-admission-domain-phases']);self.assertNotIn('sunfish-elf-receipt-operations',graph.get('default',[]))
if __name__=='__main__':unittest.main()
