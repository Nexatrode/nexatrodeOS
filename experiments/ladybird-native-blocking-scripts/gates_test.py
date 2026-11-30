# SPDX-License-Identifier: BSD-2-Clause
import tempfile,threading,unittest
from pathlib import Path
import gates
class Barriers(unittest.TestCase):
 def setUp(self):self.temp=tempfile.TemporaryDirectory();gates.configure(Path(self.temp.name))
 def tearDown(self):gates.release_all();self.temp.cleanup()
 def reader(self,path):
  done=threading.Event();data=[]
  def work():data.append(gates.Content({path:('text/javascript',b'payload')})[path]);done.set()
  thread=threading.Thread(target=work);thread.start();gates.wait_entered(path);return done,data,thread
 def test_response_really_waits_for_explicit_release(self):
  p='/blocking-test.js';gates.arm(p);done,data,t=self.reader(p)
  self.assertFalse(done.wait(.02));gates.release(p);t.join(1);self.assertTrue(done.is_set());self.assertEqual(data,[('text/javascript',b'payload')])
 def test_cleanup_releases_pending_response(self):
  p='/blocking-cleanup.css';gates.arm(p);done,data,t=self.reader(p);gates.release_all();t.join(1);self.assertTrue(done.is_set())
 def test_one_resource_does_not_release_another(self):
  a='/blocking-one.js';b='/blocking-two.js';gates.arm(a);gates.arm(b);done,data,t=self.reader(b)
  gates.release(a);self.assertFalse(done.wait(.02));gates.release(b);t.join(1);self.assertTrue(done.is_set())
 def test_unsafe_gate_paths_and_rearm_rejected(self):
  for p in ('https://example.com/x.js','/unrelated.js','/blocking-page.html'):
   with self.assertRaises(AssertionError):gates.arm(p)
  p='/blocking-rearm.js';gates.arm(p)
  with self.assertRaises(AssertionError):gates.arm(p)
  gates.release(p);gates.arm(p);gates.release(p)
if __name__=='__main__':unittest.main()
