"""Final source, compiled binary, and expired-path witness must agree."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile,unittest
from unittest.mock import patch
import sunfish_panel_compile_capture as capture
class Capture(unittest.TestCase):
 def test_nested_source_edit_is_captured_at_final_compiler_boundary(self):
  with tempfile.TemporaryDirectory()as tmp:
   d=Path(tmp);source=d/'source/panel.rs';source.parent.mkdir();archive=d/'capture';archive.mkdir();source.write_text('fn main(){println!("EARLY");}\n');(archive/'panel.rs').write_bytes(source.read_bytes())
   source.write_text('fn main(){assert_eq!(7,7,"FINAL ASSERTION");println!("FINAL");}\n')
   args=['rustc','+nightly-2026-09-25','--edition=2024','--emit','link,dep-info='+str(archive/'panel.d'),str(source),'-o',str(archive/'panel')]
   with patch.dict(os.environ,SUNFISH_BURST_CAPTURE=str(archive)):
    capture.capture_final(args);subprocess.run(args,check=True)
   self.assertEqual(subprocess.check_output([str(archive/'panel')],text=True).strip(),'FINAL')
   self.assertEqual((archive/'panel.rs').read_bytes(),source.read_bytes(),'archive must match final source actually passed to rustc')
   witness=json.loads((archive/'compiled-source.json').read_text());self.assertEqual(witness['sha256'],hashlib.sha256(source.read_bytes()).hexdigest());self.assertEqual(witness['compiler_input_path'],str(source.resolve()));self.assertEqual(witness['compiler_args'],args)
   source.unlink();resolved,proof=capture.resolve_archived_input(source,archive);self.assertEqual(resolved,(archive/'panel.rs').resolve());self.assertEqual(proof,(archive/'compiled-source.json').resolve())
   for change in ['missing','wrong-input','tampered-source']:
    original=(archive/'compiled-source.json').read_bytes();original_source=(archive/'panel.rs').read_bytes()
    if change=='missing':(archive/'compiled-source.json').unlink()
    elif change=='wrong-input':bad=dict(witness,compiler_input_path=str(d/'another/panel.rs'));(archive/'compiled-source.json').write_text(json.dumps(bad))
    else:(archive/'panel.rs').write_text('stale or modified')
    with self.assertRaises((AssertionError,FileNotFoundError)):capture.resolve_archived_input(source,archive)
    (archive/'compiled-source.json').write_bytes(original);(archive/'panel.rs').write_bytes(original_source)
if __name__=='__main__':unittest.main()
