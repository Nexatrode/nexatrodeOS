import unittest,subprocess,sys
from sunfish_tftp_select_replay import compare,SAMPLE,split_ops

def log(count,repeat):
 ops='['+', '.join(SAMPLE*repeat)+']'
 return '\n'.join(f'SELECT_BATCH_OWNER wrap={w} result=Ok(ResponseQueued) raw=[1,2] packets=[[3,4]] io={ops} words=[5,6] inflight=0 held=1 retained=true server=1'for w in ['false','true'])+f'\ntest result: ok. {count} passed; 0 failed;'
class Replay(unittest.TestCase):
 def test_complete_sample_only_and_ambiguous_positions(self):
  result=compare(log(8,1),log(2,2));self.assertEqual(result['true']['possible_sample_removal_positions'],[0,12]);self.assertEqual(split_ops('[Write(0, [1, 2]), Barrier(Acquire)]'),['Write(0, [1, 2])','Barrier(Acquire)'])
 def test_unrun_missing_duplicate_state_wire_and_wrong_io_rejected(self):
  a,b=log(8,1),log(2,2)
  cases=[('',b),(a.replace('8 passed','0 passed'),b),(a.splitlines()[0],b),(a.replace('wrap=true','wrap=false'),b),(a.replace('inflight=0','inflight=1'),b),(a.replace('raw=[1,2]','raw=[9]'),b),(a,b.replace('2 passed','0 passed')),(a,log(2,1)),(a.replace('Desc(0)','Tail(0)'),b),(a.replace('io=[','io=[Write(3, [9]), '),b)]
  for x,y in cases:
   with self.subTest(output=x[:45]):
    with self.assertRaises(AssertionError):compare(x,y)
 def test_exact_summary_counts(self):
  for a,b in [(log(18,1),log(2,2)),(log(8,1),log(12,2))]:
   with self.assertRaises(AssertionError):compare(a,b)
 def test_optimized_python_cannot_accept_bad_proof(self):
  code="import sys;sys.path.insert(0,'tests');from sunfish_tftp_select_replay_test import log;from sunfish_tftp_select_replay import compare;print(compare(log(8,1).replace('raw=[1,2]','raw=[9]'),log(2,1)))"
  result=subprocess.run([sys.executable,'-O','-c',code],capture_output=True,text=True)
  self.assertNotEqual(result.returncode,0,'Optimized interpreter silently accepted invalid proof');self.assertIn('Replay proof requires',result.stderr)
if __name__=='__main__':unittest.main()
