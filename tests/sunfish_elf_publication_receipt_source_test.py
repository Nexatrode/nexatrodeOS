from pathlib import Path
import re,subprocess,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='75cbf7476c48203bd13b88ed50f3a5349115b52c'
def without_registry_grant_headers(s):
 s=re.sub(r'/\* REGISTRY_GRANT_HEADERS_BEGIN \*/\n.*?/\* REGISTRY_GRANT_HEADERS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# REGISTRY_GRANT_HEADERS_BEGIN\n.*?# REGISTRY_GRANT_HEADERS_END\n','',s,flags=re.S)
def without_elf_wait_startup(s):
 s=without_registry_grant_headers(s)
 s=re.sub(r'/\* ELF_WAIT_STARTUP_BEGIN \*/\n.*?/\* ELF_WAIT_STARTUP_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_WAIT_STARTUP_BEGIN\n.*?# ELF_WAIT_STARTUP_END\n','',s,flags=re.S)
def without_storage_reply_followup(s):
 s=without_elf_wait_startup(s)
 s=re.sub(r'/\* STORAGE_REPLY_FOLLOWUP_BEGIN \*/\n.*?/\* STORAGE_REPLY_FOLLOWUP_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STORAGE_REPLY_FOLLOWUP_BEGIN\n.*?# STORAGE_REPLY_FOLLOWUP_END\n','',s,flags=re.S)
def without_storage_reply_turn(s):
 s=without_storage_reply_followup(s)
 s=re.sub(r'/\* STORAGE_REPLY_TURN_BEGIN \*/\n.*?/\* STORAGE_REPLY_TURN_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STORAGE_REPLY_TURN_BEGIN\n.*?# STORAGE_REPLY_TURN_END\n','',s,flags=re.S)
def without_step_boundaries(s):
 s=without_storage_reply_turn(s)
 s=re.sub(r'/\* STORAGE_STEP_BOUNDARIES_BEGIN \*/\n.*?/\* STORAGE_STEP_BOUNDARIES_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STORAGE_STEP_BOUNDARIES_BEGIN\n.*?# STORAGE_STEP_BOUNDARIES_END\n','',s,flags=re.S)
def without_storage_work(s):
 s=without_step_boundaries(s)
 s=re.sub(r'/\* STARTUP_STORAGE_WORK_BEGIN \*/\n.*?/\* STARTUP_STORAGE_WORK_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STARTUP_STORAGE_WORK_BEGIN\n.*?# STARTUP_STORAGE_WORK_END\n','',s,flags=re.S)
def without_startup_prequeue(s):
 s=without_storage_work(s)
 s=re.sub(r'/\* STARTUP_PREQUEUE_BEGIN \*/\n.*?/\* STARTUP_PREQUEUE_END \*/\n','',s,flags=re.S)
 return re.sub(r'# STARTUP_PREQUEUE_BEGIN\n.*?# STARTUP_PREQUEUE_END\n','',s,flags=re.S)
def without_auth_startup(s):
 s=without_startup_prequeue(s)
 s=re.sub(r'/\* AUTH_STARTUP_GAP_BEGIN \*/\n.*?/\* AUTH_STARTUP_GAP_END \*/\n','',s,flags=re.S)
 return re.sub(r'# AUTH_STARTUP_GAP_BEGIN\n.*?# AUTH_STARTUP_GAP_END\n','',s,flags=re.S)
def without_admission_costs(s):
 s=without_auth_startup(s)
 s=re.sub(r'/\* ADMISSION_COST_VIEW_BEGIN \*/\n.*?/\* ADMISSION_COST_VIEW_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ADMISSION_COST_VIEW_BEGIN\n.*?# ADMISSION_COST_VIEW_END\n','',s,flags=re.S)
def without_inline_admission(s):
 s=without_admission_costs(s)
 s=re.sub(r'/\* INLINE_ADMISSION_BEGIN \*/\n.*?/\* INLINE_ADMISSION_END \*/\n','',s,flags=re.S)
 return re.sub(r'# INLINE_ADMISSION_BEGIN\n.*?# INLINE_ADMISSION_END\n','',s,flags=re.S)
def without_snapshot_inline(s):
 s=without_inline_admission(s)
 block='/* SNAPSHOT_INLINE_ATTR_BEGIN */\n    #[cfg_attr(feature="sunfish-snapshot64-inline",inline(always))]\n    #[cfg_attr(not(feature="sunfish-snapshot64-inline"),inline(never))]\n/* SNAPSHOT_INLINE_ATTR_END */\n'
 s=s.replace(block,'    #[inline(never)]\n')
 s=re.sub(r'/\* SNAPSHOT_INLINE_BEGIN \*/\n.*?/\* SNAPSHOT_INLINE_END \*/\n','',s,flags=re.S)
 return re.sub(r'# SNAPSHOT_INLINE_BEGIN\n.*?# SNAPSHOT_INLINE_END\n','',s,flags=re.S)
def without_snapshot64(s):
 s=without_snapshot_inline(s)
 s=re.sub(r'/\* SMP2P_SNAPSHOT64_BEGIN \*/\n.*?/\* SMP2P_SNAPSHOT64_END \*/\n','',s,flags=re.S)
 return re.sub(r'# SMP2P_SNAPSHOT64_BEGIN\n.*?# SMP2P_SNAPSHOT64_END\n','',s,flags=re.S)
def without_pairs(s):
 s=without_snapshot64(s)
 s=re.sub(r'/\* SMEM_PAIRS_BEGIN \*/\n.*?/\* SMEM_PAIRS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# SMEM_PAIRS_BEGIN\n.*?# SMEM_PAIRS_END\n','',s,flags=re.S)
def without_halfwords(s):
 s=without_pairs(s)
 s=re.sub(r'/\* SMEM_HALFWORDS_BEGIN \*/\n.*?/\* SMEM_HALFWORDS_END \*/\n','',s,flags=re.S)
 return re.sub(r'# SMEM_HALFWORDS_BEGIN\n.*?# SMEM_HALFWORDS_END\n','',s,flags=re.S)
def without_control_sites(s):
 s=without_halfwords(s)
 s=re.sub(r'/\* ELF_CONTROL_SITES_BEGIN \*/\n.*?/\* ELF_CONTROL_SITES_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_CONTROL_SITES_BEGIN\n.*?# ELF_CONTROL_SITES_END\n','',s,flags=re.S)
def without_operation_phases(s):
 s=without_control_sites(s)
 s=re.sub(r'/\* ELF_OPERATION_PHASES_BEGIN \*/\n.*?/\* ELF_OPERATION_PHASES_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_OPERATION_PHASES_BEGIN\n.*?# ELF_OPERATION_PHASES_END\n','',s,flags=re.S)
def without_admission_receipt(s):
 s=without_operation_phases(s)
 s=re.sub(r'/\* ELF_RECEIPT_WORK_BEGIN \*/\n.*?/\* ELF_RECEIPT_WORK_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_RECEIPT_WORK_BEGIN\n.*?# ELF_RECEIPT_WORK_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_STARTUP_RECEIPT_BEGIN \*/\n.*?/\* ELF_STARTUP_RECEIPT_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_STARTUP_RECEIPT_BEGIN\n.*?# ELF_STARTUP_RECEIPT_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_ACK_HANDOFF_BEGIN \*/\n.*?/\* ELF_ACK_HANDOFF_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_ACK_HANDOFF_BEGIN\n.*?# ELF_ACK_HANDOFF_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_ADMISSION_CONTROL_BEGIN \*/\n.*?/\* ELF_ADMISSION_CONTROL_END \*/\n','',s,flags=re.S)
 s=re.sub(r'# ELF_ADMISSION_CONTROL_BEGIN\n.*?# ELF_ADMISSION_CONTROL_END\n','',s,flags=re.S)
 s=re.sub(r'/\* ELF_ADMISSION_RECEIPT_BEGIN \*/\n.*?/\* ELF_ADMISSION_RECEIPT_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_ADMISSION_RECEIPT_BEGIN\n.*?# ELF_ADMISSION_RECEIPT_END\n','',s,flags=re.S)
def without_publication_receipt(s):
 s=without_admission_receipt(s)
 s=re.sub(r'/\* ELF_PUBLICATION_RECEIPT_BEGIN \*/\n.*?/\* ELF_PUBLICATION_RECEIPT_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_PUBLICATION_RECEIPT_BEGIN\n.*?# ELF_PUBLICATION_RECEIPT_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_ack_handoff_is_read_only_and_default_off(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']
  self.assertEqual(graph['sunfish-elf-ack-handoff'],['sunfish-elf-admission-control'])
  self.assertNotIn('sunfish-elf-ack-handoff',graph.get('default',[]))
  source=(ROOT/'rust/src/pixel_mpss_elf_admission_control.rs').read_text()
  for forbidden in ['clock()', 'revalidate(', 'unsafe', 'write_volatile',
                    'read_volatile', 'mut ModemOwner', 'queue_reply(']:
   self.assertNotIn(forbidden,source)
 def test_admission_control_is_a_read_only_default_off_view(self):
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']
  self.assertEqual(graph['sunfish-elf-admission-control'],['sunfish-elf-admission-receipt'])
  self.assertNotIn('sunfish-elf-admission-control',graph.get('default',[]))
  source=(ROOT/'rust/src/pixel_mpss_elf_admission_control.rs').read_text()
  for forbidden in ['clock()', 'revalidate(', 'unsafe', 'write_volatile', 'read_volatile',
                    'mut ModemOwner', 'queue_reply(', 'Vec<']:
   self.assertNotIn(forbidden,source)
  self.assertEqual(without_admission_receipt(source),'')
 def test_admission_receipt_parent_and_scope(self):
  revision='5b417621268a7aa25301a43f86e3eac893689acf'
  paths=['rust/Cargo.toml','rust/src/pixel_mpss_elf_retry_work.rs','rust/src/qcom_elf_transmit_work.rs',
         'rust/src/qcom_fifo_elf_admission_domain.rs','rust/src/qcom_fifo_elf_receipt.rs',
         'tests/sunfish_elf_retry_work_adapter_cases.rs']
  for path in paths:
   self.assertEqual(without_admission_receipt((ROOT/path).read_text()),subprocess.check_output(['git','show',revision+':'+path],text=True),path)
  graph=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features']
  self.assertEqual(graph['sunfish-elf-admission-receipt'],['sunfish-elf-publication-receipt'])
  self.assertNotIn('sunfish-elf-admission-receipt',graph.get('default',[]))
 def test_parent_recovery_no_transport_or_clock_changes(self):
  for name in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'rust'],text=True).splitlines():
   if name.endswith('.rs')or name=='rust/Cargo.toml':self.assertEqual(without_publication_receipt((ROOT/name).read_text()),subprocess.check_output(['git','show',BASE+':'+name],text=True),name)
 def test_leaf_default_off_and_read_only(self):
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-elf-publication-receipt'],['sunfish-elf-retry-work']);self.assertNotIn('sunfish-elf-publication-receipt',g.get('default',[]))
  s=(ROOT/'rust/src/pixel_mpss_elf_publication_receipt.rs').read_text()
  for forbidden in ['clock()','revalidate(','unsafe','write_volatile','read_volatile','mut ModemOwner','queue_reply(']:self.assertNotIn(forbidden,s)
if __name__=='__main__':unittest.main()
