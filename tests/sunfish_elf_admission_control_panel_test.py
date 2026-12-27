from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import sunfish_elf_retry_work_panel_test as base

ROOT = Path(__file__).resolve().parents[1]


class AdmissionControl(unittest.TestCase):
    def test_exact_control_projection(self):
        captured = {}

        def capture(args, **kwargs):
            fixture = next(Path(arg) for arg in args if str(arg).endswith('/panel.rs'))
            captured.update(args=args, code=fixture.read_text(), root=fixture.parent)
            raise base.Stop()

        with patch.object(base.subprocess, 'run', capture), self.assertRaises(base.Stop):
            base.Panel('test_actual_retry_work_panel').test_actual_retry_work_panel()
        original = captured['code']
        code = original[:original.index(' let draw=')]
        code = code.replace('fn main(){', '#[path="'+str(ROOT/'rust/src/pixel_mpss_elf_admission_control.rs')+'"]mod control_view;\nfn main(){')
        code += original[original.index(' const GLYPHS:'):original.index(' for row in[2,3,4,6,7,16')]
        code += r'''
        let draw=|r:&RuntimeDomain,o:&ModemOwner| {
            d.rows.borrow_mut().clear(); d.wires.borrow_mut().clear();
            r.show_elf_admission_control(&d,o);
        };
        let wire=|row,lane| d.wires.borrow().iter().rev().find(|entry|
            entry.0==row && entry.1==lane).map(|entry|entry.2.clone()).unwrap_or_default();
        o.trace.txn4=Some(Txn4{received:Some(110),queued:Some(120),
            published:Some(130),done:Some(140),elf_waits:0});
        {
            let elf=o.trace.elf.as_mut().unwrap();
            elf.received=Some(20);elf.queued=Some(30);elf.published=Some(40);elf.done=Some(50);
            let prior=o.old.predecessor.as_mut().unwrap();
            prior.queued_at=Some(35);prior.published_at=Some(40);prior.done_at=Some(80);
            let fifo=o.fifo.as_mut().unwrap();
            fifo.peer_tail_at=Some(45);
            fifo.completion.as_mut().unwrap().last_absent=Some(75);
            fifo.completion.as_mut().unwrap().first_visible=Some(76);
        }
        o.old.target=Some(Pair{older_transaction:3,newer_transaction:4,
            peer:Address{node:0,port:9},publication_frozen:true,
            publication:Some(Pub{transaction:4,bytes:224,calls:13,mask:0x2468,
                turn_gates:[1,2,3,4,5,6,7,8],grant_gates:[11,12,13,14,15,16,17,18,19,20,21,22],
                ..Default::default()}),prearm:Pre::default(),conversion:Conversion::default()});
        let header=WorkHeader{at:Some(900),tx:false,command:9,channel:2,parameter:0x61,
            bytes:72,qrtr:Some([6,0xeeee,0xdddd]),qmi:None,del_client:Some([0,0x49]),tftp:None};
        let mut headers=[None;40];
        for index in 0..40 { headers[index]=Some(WorkHeader {
            at:Some(900+index as u64),parameter:0x61+index as u32,..header
        }); }
        o.work=Some(Work{peer:Address{node:0,port:9},start:Some(800),end:Some(1000),finished:true,
            headers,rx:31,tx:9,omitted:7,unparsed:0,unknown_times:0,other_commands:0,
            rx_commands:[0;16],tx_commands:[0;16]});
        o.work.as_mut().unwrap().headers[0].as_mut().unwrap().tx=true;
        draw(&r,&o);
        assert_eq!(values(2),[0,1,31,9,7,1]);
        assert_eq!(values(3),[20,30,40,50]);
        assert_eq!(values(4),[35,40,45,80,76,96]);
        assert_eq!(values(5),[110,120,130,140,75,3]);
        assert_eq!(values(6),[13,0x2468,1,4,224]);
        assert_eq!(wire(6,3),[1,2,3,4,5,6,7,8]);
        assert_eq!(wire(7,3),[17,18,19,20,21,22]);
        assert_eq!(values(20),[500,273,227,80,8,0]);
        assert_eq!(wire(21,0),[1,60,1,0x11]);
        assert_eq!(wire(21,1),[0x00033b04,0xf1230000,0x00042804,0xe2340000]);
        assert_eq!(wire(25,0),[3,180,3,7,1,1,0,0]);
        assert_eq!(wire(25,3),[u32::MAX;8]);
        assert_eq!(wire(26,3),[1,2,3,4]);
        assert_eq!(wire(10,0),[900,0x80020009,0x61,72,6,0xeeee,0xdddd,0,0x49]);
        for index in 1..40 {
            assert_eq!(wire(10+index/4,index%4),
                [900+index as u32,0x20009,0x61+index as u32,72,6,0xeeee,0xdddd,0,0x49]);
        }
        for row in [2,3,4,5,6,8,9,20,26,27,28] {primary(&pixels,row,&values(row));}
        for (row,lane) in [(6,3),(7,2),(7,3),(8,3),(26,3)]
            .into_iter().chain((10..20).flat_map(|row| (0..4).map(move |lane|(row,lane))))
            .chain((21..26).flat_map(|row|(0..4).map(move |lane|(row,lane)))) {
            physical(&pixels,row,lane,&wire(row,lane));
        }
        let clean=pixels.to_vec();
        pixels.fill(0xff0000);draw(&r,&o);
        for frame in 0..2 {
            let start=frame*n+252*1080;let end=frame*n+(180+29*72)*1080;
            assert_eq!(&clean[start..end],&pixels[start..end]);
        }
        o.old.target.as_mut().unwrap().peer.port=10;
        draw(&r,&o);
        assert_eq!(values(2),[0,0,u32::MAX,u32::MAX,u32::MAX,u32::MAX]);
        assert_eq!(wire(10,0),[u32::MAX;9]);
        o.old.target.as_mut().unwrap().peer.port=9;
        o.old.target.as_mut().unwrap().publication.as_mut().unwrap().transaction=5;
        draw(&r,&o);
        assert_eq!(values(6)[..2],[u32::MAX;2]);
        o.work.as_mut().unwrap().headers.fill(None);
        o.work.as_mut().unwrap().headers[0]=Some(WorkHeader {
            qrtr:None,del_client:None,qmi:Some((2,4,0x21)),..header
        });
        draw(&r,&o);
        assert_eq!(wire(10,0),[900,0x20009,0x61,72,u32::MAX,u32::MAX,u32::MAX,0x20004,0x21]);
        assert_eq!(wire(10,1),[u32::MAX;9]);
        r.hz=0;draw(&r,&o);
        assert_eq!(values(3),[u32::MAX;4]);
        assert_eq!(wire(10,0)[0],u32::MAX);
        }
        '''
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            (root/'panel.rs').write_text(code)
            args=[arg.replace(str(captured['root']),str(root))for arg in captured['args']]
            compiled=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(compiled.returncode,0,compiled.stderr)
            result=subprocess.run([str(root/'panel')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr+result.stdout)


if __name__=='__main__':
    unittest.main()
