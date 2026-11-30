from pathlib import Path
import os,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Model(unittest.TestCase):
 def test_actual_trace_model(self):
  src=Path(os.getenv('SUNFISH_REUSE_ACK_RX_MODEL_SOURCE',str(ROOT/'rust/src/qcom_reuse_ack_rx_trace.rs')))
  with tempfile.TemporaryDirectory()as d:
   exe=str(Path(d)/'model');subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test',str(src),'-o',exe],check=True);subprocess.run([exe],check=True)
if __name__=='__main__':unittest.main()
