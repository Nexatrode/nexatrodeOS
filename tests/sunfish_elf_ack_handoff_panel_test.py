from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import sunfish_elf_admission_control_panel_test as base

class Captured(Exception):
    pass

class Handoff(unittest.TestCase):
    def test_exact_handoff_evidence(self):
        captured={}
        def capture(args, **kwargs):
            source=next(Path(arg) for arg in args if str(arg).endswith('/panel.rs'))
            captured.update(args=args,source=source.read_text(),root=source.parent)
            raise Captured()
        with patch.object(base.subprocess,'run',capture),self.assertRaises(Captured):
            base.AdmissionControl('test_exact_control_projection').test_exact_control_projection()
        code=captured['source'].split('        let draw=|r:&RuntimeDomain,o:&ModemOwner| {',1)[0]
        code=code.replace('struct Pair{','struct Pair{ack_followup:HandAck,return_burst:Burst,')
        code=code.replace('struct Work{','struct Work{post_burst:HandPost,')
        definitions=r'''
        #[derive(Clone,Copy,Default)]struct HandAck{started:bool,finished:bool,result:u8,rx_veto:bool,
            work_before:Option<u32>,work_after:Option<u32>,command:Option<u16>,parameter:u32,fresh_rx:Option<(u32,u32)>}
        #[derive(Clone,Copy,Default)]struct Burst{started:bool,finished:bool,attempts:u8,commits:u8,
            end_reason:u8,published:Option<bool>,returned:u32,results:u32,rx:Option<(u32,u32)>,
            before:Option<u32>,after:Option<u32>}
        #[derive(Clone,Copy,Default)]struct HandPost{calls:u32,omitted:u32,finished:bool,active:bool,records:[Option<Step>;8]}
        #[derive(Clone,Copy)]struct HandState{flags:u32,backing:Option<u32>,requested:u32,fitting:Option<u32>}
        #[derive(Clone,Copy)]struct StepHeader{at:Option<u64>,command:u16,parameter:u32}
        #[derive(Clone,Copy)]struct Step{before:Option<u32>,after:Option<u32>,result:u8,priority:Option<u8>,
            grant:Option<u8>,state:Option<HandState>,header:Option<StepHeader>,published_after:Option<bool>,
            guarded:bool,followup:Option<u8>,rx:Option<(u32,u32)>,wire_qrtr:Option<[u32;3]>}
        '''
        code=code.replace('fn main(){',definitions+'\nfn main(){')
        code+=r'''
        o.old.target=Some(Pair{older_transaction:3,newer_transaction:4,peer:Address{node:0,port:9},
            publication_frozen:true,publication:Some(Pub{transaction:4,calls:35,bytes:224,..Default::default()}),
            prearm:Pre::default(),conversion:Conversion::default(),
            ack_followup:HandAck{started:true,finished:true,result:1,rx_veto:true,
                work_before:Some(20),work_after:Some(20),command:None,parameter:0,fresh_rx:Some((8,0))},
            return_burst:Burst{started:true,finished:true,attempts:3,commits:2,end_reason:2,
                published:Some(false),returned:0x48,results:0x010505,rx:Some((8,0)),before:Some(22),after:Some(24)}});
        let step=Step{before:Some(25),after:Some(26),result:5,priority:Some(2),grant:Some(1),
            state:Some(HandState{flags:0xf0ab,backing:Some(0x48),requested:52,fitting:Some(0x11)}),
            header:Some(StepHeader{at:Some(1000),command:6,parameter:0x51}),
            published_after:Some(false),guarded:true,followup:None,rx:Some((16,0)),
            wire_qrtr:Some([7,0x4003,9])};
        let records=std::array::from_fn(|index|Some(Step {
            before:Some(25+index as u32),after:Some(26+index as u32),
            header:Some(StepHeader{at:Some(1000+index as u64),command:6,parameter:0x51+index as u32}),..step}));
        o.work=Some(Work{post_burst:HandPost{calls:12,omitted:4,finished:true,active:false,records},
            peer:Address{node:0,port:9},start:Some(800),end:Some(2000),finished:true,
            headers:[None;40],rx:19,tx:26,omitted:5,unparsed:0,unknown_times:0,
            other_commands:0,rx_commands:[0;16],tx_commands:[0;16]});
        let draw=|r:&RuntimeDomain,o:&ModemOwner|{
            d.rows.borrow_mut().clear();d.wires.borrow_mut().clear();
            r.show_elf_admission_control(&d,o);
        };
        let wire=|row,lane|d.wires.borrow().iter().rev().find(|entry|entry.0==row&&entry.1==lane)
            .map(|entry|entry.2.clone()).unwrap_or_default();
        draw(&r,&o);
        assert_eq!(values(10),[1,1,1,1,20,20]);
        assert_eq!(wire(10,3),[u32::MAX,u32::MAX,8,0,0,0,0,0]);
        assert_eq!(values(11),[1,1,3,2,2,0]);
        assert_eq!(wire(11,3),[0x48,0x010505,8,0,22,24]);
        for index in 0..8 {
            assert_eq!(wire(12+index,0),[25+index as u32,26+index as u32,5,2,1,0xf0ab,16,0]);
            assert_eq!(wire(12+index,1),[1000+index as u32,6,0x51+index as u32,0x48,52,0x11,0,1,u32::MAX]);
            assert_eq!(wire(12+index,2),[12,4,1,0,7,0x4003,9]);
            for lane in 0..3{physical(&pixels,12+index,lane,&wire(12+index,lane));}
        }
        for row in [2,3,4,5,6,8,9,10,11,20,26,27,28]{primary(&pixels,row,&values(row));}
        let clean=pixels.to_vec();pixels.fill(0xff0000);draw(&r,&o);
        for frame in 0..2 {
            let start=frame*n+252*1080;let end=frame*n+(180+29*72)*1080;
            assert_eq!(&clean[start..end],&pixels[start..end]);
        }
        o.old.target.as_mut().unwrap().peer.port=10;draw(&r,&o);
        assert_eq!(values(10),[u32::MAX;6]);
        for lane in 0..3 {assert!(wire(12,lane).iter().all(|value|*value==u32::MAX));}
        o.old.target.as_mut().unwrap().peer.port=9;
        o.work.as_mut().unwrap().post_burst.records.fill(None);
        draw(&r,&o);
        assert_eq!(wire(12,0),[u32::MAX;8]);
        assert_eq!(&wire(12,2)[..4],&[12,4,1,0]);
        let ack=&mut o.old.target.as_mut().unwrap().ack_followup;
        ack.result=6;ack.command=None;draw(&r,&o);
        assert_eq!(values(10)[3],u32::MAX);
        o.work.as_mut().unwrap().post_burst.records[0]=Some(step);
        r.hz=0;draw(&r,&o);
        assert_eq!(wire(12,1)[0],u32::MAX);
        }
        '''
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary).resolve()
            (root/'panel.rs').write_text(code)
            args=[arg.replace(str(captured['root']),str(root)) for arg in captured['args']]
            args+=['--cfg','feature="sunfish-elf-ack-handoff"']
            compiled=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(compiled.returncode,0,compiled.stderr)
            result=subprocess.run([str(root/'panel')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr+result.stdout)

if __name__=='__main__':
    unittest.main()
