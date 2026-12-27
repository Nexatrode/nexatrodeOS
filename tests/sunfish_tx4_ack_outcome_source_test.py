"""Feature-off exact parent source and bounded observation scope."""
from pathlib import Path
import re,subprocess,tomllib,unittest,io,tarfile
ROOT=Path(__file__).resolve().parents[1];BASE='9748aa2d9eb19cc0582a6d2731e2bd1faaf5726f'
ACK_RUST_PATHS={'rust/src/qcom_elf_queued_work.rs','rust/Cargo.toml','rust/src/qcom_glink_qmi.rs','rust/src/qcom_glink_fifo.rs','rust/src/qcom_tx4_ack_outcome.rs','rust/src/pixel_mpss_tx4_ack_outcome.rs','rust/src/pixel_mpss_elf_writer_receipt.rs'}
ACK_RUST_PATHS|={'rust/src/qcom_tx4_return_burst.rs','rust/src/qcom_fifo_tx4_return_burst.rs','rust/src/qcom_fifo_tx4_veto_fallback.rs','rust/src/qcom_tx4_control_work.rs'}
ACK_RUST_PATHS|={'rust/src/qcom_tx4_post_burst_gates.rs','rust/src/qcom_fifo_tx4_post_burst_gates.rs'}
ACK_RUST_PATHS|={'rust/src/qcom_tx4_credit_predecessors.rs'}
ACK_RUST_PATHS|={'rust/src/qcom_tx4_ordinary_credit_turn.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_queued_turn_outcome.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_full_control_outcome.rs'}
ACK_RUST_PATHS|={'rust/src/qcom_elf_second_grant.rs','rust/src/qcom_modem_owner.rs','rust/src/qcom_elf_normal_announcement.rs','rust/src/pixel_mpss_runtime.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_receipt_cost_ledger.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_service_io.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_checked_sample_costs.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_validation_phases.rs','rust/src/qcom_fifo_elf_receipt.rs','rust/src/sunfish_mpss_linux_transport_native.rs'}
ACK_RUST_PATHS|={'rust/src/sunfish_smmu_native.rs','rust/src/sunfish_smmu_zero_table_groups.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_admission_domain.rs', 'rust/src/qcom_elf_admission_domain.rs','rust/src/qcom_fifo_elf_admission_domain.rs','rust/src/qcom_elf_window.rs','rust/src/sunfish_mpss_linux_transport.rs'}
ACK_RUST_PATHS|={'rust/src/qcom_elf_receipt_operations.rs'}
ACK_RUST_PATHS|={'rust/src/sunfish_smmu_prepared_registers.rs'}
ACK_RUST_PATHS|={'rust/src/sunfish_smmu_table_vectors.rs','rust/src/qcom_elf_transmit_work.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_publication_receipt.rs','rust/src/qcom_elf_retry_work.rs','rust/src/pixel_mpss_elf_retry_work.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_admission_control.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_elf_receipt_work.rs'}
ACK_RUST_PATHS|={'rust/src/qcom_elf_sample_costs.rs'}
ACK_RUST_PATHS|={'rust/src/qcom_modem_status.rs','rust/src/sunfish_ipa_smem_native.rs'}
ACK_RUST_PATHS|={'rust/src/sunfish_mpss_linux_smp2p.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_auth.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_storage_costs.rs'}
ACK_RUST_PATHS|={'rust/src/pixel_mpss_runtime_irq.rs'}
ACK_PATHS=ACK_RUST_PATHS|{'tests/sunfish_elf_retry_work_cases.rs','tests/sunfish_elf_retry_work_adapter_cases.rs','tests/sunfish_elf_retry_work_native_cases.rs'}|{'tests/sunfish_elf_queued_work_cases.rs'}|{'tests/sunfish_elf_receipt_fifo_cases.rs'}|{'tests/sunfish_elf_domain_lifecycle_cases.rs'}|{'tests/sunfish_elf_window_coverage_cases.rs'}|{'tests/sunfish_smmu_table_vectors_cases.rs','tests/sunfish_smmu_table_vectors_native_cases.rs'}|{'tests/sunfish_smmu_prepared_registers_cases.rs','tests/sunfish_smmu_prepared_native_cases.rs'}|{'tests/sunfish_elf_receipt_operations_cases.rs'}|{'tests/sunfish_elf_admission_domain_cases.rs','tests/sunfish_elf_admission_lifecycle_cases.rs','tests/sunfish_elf_capacity_retry_cases.rs'}|{'tests/sunfish_smmu_zero_table_groups_cases.rs'}|{'tests/sunfish_glink_fifo_test.rs', 'tests/sunfish_elf_domain_lifecycle_cases.rs', 'tests/sunfish_mpss_linux_transport_native_cases.rs', 'tests/sunfish_elf_own_return_cases.rs'}|{'tests/sunfish_elf_normal_announcement_cases.rs','tests/sunfish_elf_second_grant_cases.rs'}|{'tests/sunfish_tx4_ordinary_credit_cases.rs'}|{'tests/sunfish_tx4_credit_predecessors_cases.rs'}|{'tests/sunfish_tx4_post_burst_gates_cases.rs','tests/sunfish_tx4_post_burst_parity_cases.rs'}|{'tests/sunfish_tx4_return_burst_cases.rs','tests/sunfish_tx4_credit_ack_cases.rs','tests/sunfish_tx4_ack_outcome_cases.rs'}
def without_ack_outcome(s):
 from sunfish_elf_validation_phases_source_test import inverse as without_elf_domain
 s=without_elf_domain(s)
 s=re.sub(r'/\* ELF_CHECKED_SAMPLES_BEGIN \*/\n.*?/\* ELF_CHECKED_SAMPLES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_CHECKED_SAMPLES_BEGIN\n.*?# ELF_CHECKED_SAMPLES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_FULL_SERVICE_BEGIN \*/\n.*?/\* ELF_FULL_SERVICE_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_SERVICE_BEGIN\n.*?# ELF_FULL_SERVICE_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_RECEIPT_LEDGER_BEGIN \*/\n.*?/\* ELF_RECEIPT_LEDGER_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_RECEIPT_LEDGER_BEGIN\n.*?# ELF_RECEIPT_LEDGER_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_SECOND_BEGIN \*/\n.*?/\* ELF_SECOND_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_SECOND_BEGIN\n.*?# ELF_SECOND_END\n','',s,flags=re.S)
 s=s.replace('   let unused=!t.elf_normal_announcement_used;\n','').replace('t.elf_ready_credit_target&&unused&&','t.elf_ready_credit_target&&!t.elf_normal_announcement_used&&')
 s=re.sub(r'/\* ELF_FULL_OUTCOME_BEGIN \*/\n.*?/\* ELF_FULL_OUTCOME_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_FULL_OUTCOME_BEGIN\n.*?# ELF_FULL_OUTCOME_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_QUEUED_OUTCOME_BEGIN \*/\n.*?/\* ELF_QUEUED_OUTCOME_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_QUEUED_OUTCOME_BEGIN\n.*?# ELF_QUEUED_OUTCOME_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_ORDINARY_CREDIT_BEGIN \*/\n.*?/\* TX4_ORDINARY_CREDIT_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# TX4_ORDINARY_CREDIT_BEGIN\n.*?# TX4_ORDINARY_CREDIT_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_CREDIT_PREDECESSORS_BEGIN \*/\n.*?/\* TX4_CREDIT_PREDECESSORS_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# TX4_CREDIT_PREDECESSORS_BEGIN\n.*?# TX4_CREDIT_PREDECESSORS_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_POST_BURST_GATES_BEGIN \*/\n.*?/\* TX4_POST_BURST_GATES_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# TX4_POST_BURST_GATES_BEGIN\n.*?# TX4_POST_BURST_GATES_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_RETURN_BURST_BEGIN \*/\n.*?/\* TX4_RETURN_BURST_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# TX4_RETURN_BURST_BEGIN\n.*?# TX4_RETURN_BURST_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_VETO_FALLBACK_BEGIN \*/\n.*?/\* TX4_VETO_FALLBACK_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# TX4_VETO_FALLBACK_BEGIN\n.*?# TX4_VETO_FALLBACK_END\n','',s,flags=re.S)
 s=re.sub(r'/\* TX4_ACK_OUTCOME_BEGIN \*/\n.*?/\* TX4_ACK_OUTCOME_END \*/\n','',s,flags=re.S)
 return re.sub(r'# TX4_ACK_OUTCOME_BEGIN\n.*?# TX4_ACK_OUTCOME_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_parent_exact_inverse(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(without_ack_outcome((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  for n in ['rust/src/qcom_tx4_ack_outcome.rs','rust/src/pixel_mpss_tx4_ack_outcome.rs','tests/sunfish_tx4_ack_outcome_cases.rs']:self.assertEqual(without_ack_outcome((ROOT/n).read_text()),'')
 def test_scope_and_graph(self):
  self.assertEqual(tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']['sunfish-tx4-ack-outcome'],['sunfish-elf-admission-between'])
  changed={n for n in subprocess.check_output(['git','diff','--name-only',BASE,'--','rust','tests'],text=True).splitlines()if n.endswith('.rs')or n=='rust/Cargo.toml'};self.assertEqual(changed,ACK_PATHS)
if __name__=='__main__':unittest.main()
