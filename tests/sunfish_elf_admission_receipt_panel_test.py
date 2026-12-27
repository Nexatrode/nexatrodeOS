from pathlib import Path
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import sunfish_elf_retry_work_panel_test as base


class AdmissionReceipt(unittest.TestCase):
    def test_selected_panel(self):
        captured = {}

        def capture(args, **kwargs):
            self.assertEqual(args[0], 'rustc')
            fixture = next(Path(arg) for arg in args if str(arg).endswith('/panel.rs'))
            captured.update(args=args, code=fixture.read_text(), root=fixture.parent)
            raise base.Stop()

        with patch.object(base.subprocess, 'run', capture), self.assertRaises(base.Stop):
            base.Panel('test_actual_retry_work_panel').test_actual_retry_work_panel()

        original = captured['code']
        code = original[:original.index(' assert_eq!(values(4)')]
        code = code.replace('ELF RETRY AND REVALIDATE', 'ELF ADMIT AND CHECKS')
        code += original[original.index(' const GLYPHS:'):original.index(' for row in[2,3,4,6,7,16')]
        code += r'''
        o.ef = Some(ElfFifo {
            armed_at: Some(123), unread_at_arm: 0, remote_intent: 7,
            fifo: o.fifo.unwrap(), core_done_at: Some(220),
        });
        let tx = o.tx.as_mut().unwrap();
        tx.window_calls[1] = Some([3,3,2,3]);
        tx.record_receipt_check([42,1667],false,[Some([0;4]),Some([1,1,0,1])],[Some([0;4]);2]);
        tx.record_receipt_check([42,3892],false,[Some([0;4]),Some([1;4])],[Some([0;4]),Some([1;4])]);
        draw(&r,&o);
        assert_eq!(values(4), [500,273,227,80,8,0]);
        assert_eq!(wire(8,2), [1,60,1,0x11,49,10,1,2]);
        assert_eq!(values(21), [2,0,1,0,1,1]);
        assert_eq!(wire(21,3), [42,1667,42,1667]);
        assert_eq!(values(22), [1,1,0,1,8,11]);
        assert_eq!(wire(22,3), [1,1,0,1]);
        assert_eq!(wire(24,2), [3,180,3,7,1,1,0,0]);
        assert_eq!(wire(24,3), [5,200,4,8,0,1,0,0]);
        assert_eq!(wire(25,2), [6,220,5,7,0,0,1,0]);
        assert_eq!(wire(25,3), [u32::MAX;8]);
        for row in [4,20,21,22,23,26,27,28] {primary(&pixels,row,&values(row));}
        for (row,lane) in [(8,2),(21,3),(22,3),(24,2),(24,3),(25,2),(25,3)] {
            physical(&pixels,row,lane,&wire(row,lane));
        }
        let clean = pixels.to_vec();
        pixels.fill(0xff0000);
        draw(&r,&o);
        for frame in 0..2 {
            let start = frame*n+252*1080;
            let end = frame*n+(180+29*72)*1080;
            assert_eq!(&clean[start..end],&pixels[start..end]);
        }
        o.ef.as_mut().unwrap().fifo.finished = false;
        draw(&r,&o);
        assert_eq!(values(21)[5],u32::MAX);
        o.ef.as_mut().unwrap().fifo.finished = true;
        o.tx.as_mut().unwrap().window_calls[1] = Some([4,3,2,3]);
        draw(&r,&o);
        assert_eq!(values(21)[5],0);
        let tx = o.tx.as_mut().unwrap();
        tx.record_receipt_check([42,4000],false,[Some([1;4]),Some([0;4])],[Some([0;4]);2]);
        tx.record_receipt_check([42,4001],false,[Some([0;4]);2],[Some([0;4]);2]);
        draw(&r,&o);
        assert_eq!(values(21)[3..],[1,1,u32::MAX]);
        physical(&pixels,22,3,&[u32::MAX;4]);
        o.tx = None;
        draw(&r,&o);
        assert_eq!(values(22)[..4],[u32::MAX;4]);
        physical(&pixels,21,3,&[u32::MAX;4]);
        }
        '''
        with tempfile.TemporaryDirectory() as temp:
            root = Path(os.getenv('SUNFISH_ADMISSION_RECEIPT_CAPTURE', temp)).resolve()
            root.mkdir(exist_ok=True)
            (root/'panel.rs').write_text(code)
            args = [arg.replace(str(captured['root']), str(root)) for arg in captured['args']]
            args.extend(['--cfg','feature="sunfish-elf-publication-receipt"',
                         '--cfg','feature="sunfish-elf-admission-receipt"'])
            compiled = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            subprocess.run([str(root/'panel')], check=True)


if __name__ == '__main__':
    unittest.main()
