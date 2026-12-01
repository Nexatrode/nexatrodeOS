from pathlib import Path
import importlib.util,os,unittest
src=Path(os.getenv('SUNFISH_RETURN_CALLERS_CONTROL_SOURCE',str(Path(__file__).with_name('sunfish_return_callers_control.py'))))
spec=importlib.util.spec_from_file_location('control',src);control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)
HEADER='running 1 test\ntest qcom_glink_fifo::tx4_reuse_ack_tests::ordinary_rx_complete_feature_transcripts ... '
FOOTER='\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s\n'
def transcript(io='[Status]'):
 return [f'ORDINARY_RX_TRANSCRIPT wrap={w:04x} mode={m} results=[] wire=[] io={io} cursors=[] quarantine=false'for w in [0,0x3ff8]for m in range(12)]
GOLDEN=HEADER+'\n'.join(transcript())+FOOTER
class Control(unittest.TestCase):
 def test_real_io_difference_is_accepted(self):control.extra_io_counterexample(0,HEADER+'\n'.join(transcript('[Status, Status]'))+FOOTER,GOLDEN)
 def test_unrun_truncated_duplicate_wrong_case_and_wire_only_are_rejected(self):
  cases=[(0,'running 0 tests\ntest result: ok. 0 passed; 0 failed',GOLDEN),(1,HEADER+'\n'.join(transcript('[Status, Status]'))+FOOTER,GOLDEN),(0,HEADER+'\n'.join(transcript('[Status, Status]')[:-1])+FOOTER,GOLDEN),(0,HEADER+'\n'.join(transcript('[Status, Status]')[:-1]+[transcript('[Status, Status]')[0]])+FOOTER,GOLDEN),(0,GOLDEN.replace('wire=[]','wire=[9]'),GOLDEN),(0,GOLDEN.replace('ordinary_rx_complete_feature_transcripts','wrong_case').replace('io=[Status]','io=[Status, Status]'),GOLDEN)]
  for case in cases:
   with self.subTest(output=case[1][:80]):
    with self.assertRaises(AssertionError):control.extra_io_counterexample(*case)
if __name__=='__main__':unittest.main()
