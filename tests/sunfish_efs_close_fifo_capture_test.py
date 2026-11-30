"""Compile actual window/flow/helper code for bounded metadata edge cases."""
from pathlib import Path
import json,os,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
def item(s,name,derive=False):
 a=s.index(name);start=s.rfind('#[derive',0,a)if derive else a;b=s.index('{',a);depth=1;i=b+1
 while depth:
  depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[start:i]+'\n'
class Capture(unittest.TestCase):
 def test_actual_close_metadata(self):
  s=(ROOT/'rust/src/qcom_glink_fifo.rs').read_text();names=[('pub struct ServerCheckRxDone',True),('struct RxHeadAdvance',True),('struct ServerCheckRxWindow',False),('impl ServerCheckRxWindow',False),('pub struct RegistryReplyFifo',True),('struct RegistryReplyWindow',False),('impl RegistryReplyWindow',False)]
  body=''.join(item(s,n,d)for n,d in names);a=s.index('const RX_HEAD_HISTORY');body=s[a:s.index(';',a)+1]+'\n'+body
  impl=os.getenv('SUNFISH_EFS_CLOSE_SOURCE',str(ROOT/'rust/src/qcom_fifo_efs_close.rs'))
  # The real helper's super visibility is exercised from its parent and sibling.
  code='#[path='+json.dumps(str(ROOT/'rust/src/qcom_qrtr_flow.rs'))+']mod qcom_qrtr_flow;\nmod window{'+body+'#[path='+json.dumps(impl)+']mod capture;\n#[path='+json.dumps(str(ROOT/'tests/sunfish_efs_close_window_cases.rs'))+']mod cases;\n}'
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);(p/'test.rs').write_text(code);subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','--test','-Adead_code','--cfg','feature="sunfish-wlan-first-oack-rx-fifo"','--cfg','feature="sunfish-registry-post-reply-trace"','--cfg','feature="sunfish-efs-close-fifo"',str(p/'test.rs'),'-o',str(p/'tests')],check=True);subprocess.run([str(p/'tests'),'window::cases','--test-threads=1'],check=True)
if __name__=='__main__':unittest.main()
