from pathlib import Path
import re,io,tarfile,subprocess,tomllib,unittest
ROOT=Path(__file__).resolve().parents[1];BASE='1a3413097b381f550a03a8db16fc2168638f0cf3'
def without_coverage(s):
 from sunfish_elf_queued_work_source_test import without_queue
 s=without_queue(s)
 s=re.sub(r'/\* ELF_WINDOW_COVERAGE_BEGIN \*/\n.*?/\* ELF_WINDOW_COVERAGE_END \*/\n','',s,flags=re.S)
 return re.sub(r'# ELF_WINDOW_COVERAGE_BEGIN\n.*?# ELF_WINDOW_COVERAGE_END\n','',s,flags=re.S)
class Source(unittest.TestCase):
 def test_full_parent_restored_default_off(self):
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE,'rust','tests'])))as a:
   for e in a.getmembers():
    if e.isfile()and(e.name.endswith('.rs')or e.name=='rust/Cargo.toml'):self.assertEqual(without_coverage((ROOT/e.name).read_text()),a.extractfile(e).read().decode(),e.name)
 def test_pure_diagnostic_capture_and_feature(self):
  g=tomllib.loads((ROOT/'rust/Cargo.toml').read_text())['features'];self.assertEqual(g['sunfish-elf-window-coverage'],['sunfish-elf-table-vectors','sunfish-ordinary-return-work']);self.assertNotIn('sunfish-elf-window-coverage',g.get('default',[]))
  from sunfish_elf_queued_work_source_test import without_queue
  s=without_queue((ROOT/'rust/src/qcom_fifo_elf_receipt.rs').read_text());blocks=re.findall(r'/\* ELF_WINDOW_COVERAGE_BEGIN \*/\n(.*?)/\* ELF_WINDOW_COVERAGE_END \*/',s,re.S);self.assertEqual(len(blocks),2)
  for b in blocks:self.assertEqual(b.count('ordinary_return_io_calls()'),1);self.assertNotIn('.observe(',b);self.assertNotIn('clock(',b)
if __name__=='__main__':unittest.main()
