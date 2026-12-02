from pathlib import Path
import io,re,subprocess,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1]
BASE='0ddd77c2'
NORMAL_PATHS={'rust/Cargo.toml','rust/src/qcom_glink_qmi.rs','rust/src/qcom_glink_fifo.rs','rust/src/qcom_modem_owner.rs','rust/src/pixel_mpss_runtime.rs','rust/src/pixel_mpss_elf_writer_receipt.rs','rust/src/qcom_elf_normal_announcement.rs','rust/src/pixel_mpss_elf_normal_announcement.rs','tests/sunfish_tx4_reuse_ack_turn_cases.rs','tests/sunfish_elf_normal_announcement_cases.rs'}
from sunfish_elf_completion_work_source_test import without_completion,COMPLETION_PATHS
NORMAL_PATHS|=COMPLETION_PATHS
def without_normal(path,s):
 s=without_completion(path,s)
 s=re.sub(r'/\* ELF_NORMAL_BEGIN \*/\n.*?/\* ELF_NORMAL_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_NORMAL_BEGIN\n.*?# ELF_NORMAL_END\n','',s,flags=re.S)
class Boundary(unittest.TestCase):
 def test_checked_parent_boundaries(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust/src','rust/Cargo.toml','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(not e.name.startswith('tests/')or e.name.endswith('.rs')):self.assertEqual(without_normal(e.name,(ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
  source=(ROOT/'rust/src/qcom_elf_normal_announcement.rs').read_text().split('#[cfg(test)]')[0];self.assertNotRegex(source,r'\b(unsafe|observe|read_rx|descriptor|cursor_snapshot|clock|notify_peer|now|publish_next)\s*\(');self.assertNotIn('elf_window',source);self.assertNotIn('alloc::',source)
 def test_repository_rust_inventory(self):
  base=set(subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines());current=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],text=True).splitlines());is_rust=lambda f:f.endswith('.rs')or Path(f).name=='Cargo.toml';changed={f for f in subprocess.check_output(['git','diff','--name-only',BASE],text=True).splitlines()if is_rust(f)}|{f for f in current-base if is_rust(f)};self.assertEqual(changed,NORMAL_PATHS,'repository Rust inventory');self.assertFalse({f for f in base-current if is_rust(f)})
if __name__=='__main__':unittest.main()
