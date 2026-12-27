import os,struct,tempfile,unittest
from pathlib import Path
from desktop_boot_ready import APP_MAGIC,ready,gpu_serial_ready,locked_boot_serial_ready,cpu_serial_ready,cpu_shared_ready,cpu_boot_readiness,qemu_process_has_vm_uuid,browser_frame_address_from_report,boot_readiness_timeout_seconds
from utm_vault_key_storage import QmpPipe

class BootReadyTest(unittest.TestCase):
    def test_wrapped_first_boot_allows_full_memory_scrub(self):
        self.assertEqual(boot_readiness_timeout_seconds(True),600)
        self.assertEqual(boot_readiness_timeout_seconds(False),120)
    class FakeQmp:
        def __init__(self, memory):self.memory=memory
        def send(self, command, arguments):
            self.assert_command = command
            address=arguments['val'];size=arguments['size']
            Path(arguments['filename']).write_bytes(self.memory[address][:size])

    def state(self):
        gpu=[0]*32;gpu[0]=4;gpu[2]=2;gpu[9:11]=[2624,1644];gpu[13]=0x4d4f5431
        return gpu
    def test_rendered_apps_do_not_require_serial_markers(self):
        self.assertTrue(ready(self.state(),4,APP_MAGIC,APP_MAGIC))
    def test_virgl_readiness_probe_waits_for_guest_gpu_initialization(self):
        self.assertFalse(gpu_serial_ready('INFO Starting CapDL initializer'))
        self.assertFalse(gpu_serial_ready('DESKTOP_GPU|INIT|context'))
        self.assertTrue(gpu_serial_ready('DESKTOP_GPU|READY|retained-textures|paced-irq'))
    def test_locked_boot_is_ready_without_claiming_apps_started(self):
        trace=('SIMPLEX_SESSION|BOOT_LOCKED\nTRIO|LOCK_COMPLETE|epoch=1\n'
               'DESKTOP|WORKSPACE_READY|1280x800\nDESKTOP_GPU|frame=2\n')
        self.assertTrue(locked_boot_serial_ready(trace))
        self.assertFalse(locked_boot_serial_ready(trace.replace('DESKTOP_GPU|frame=2\n','')))
        self.assertFalse(locked_boot_serial_ready(trace+'VMFault\n'))
    def test_cpu_readiness_ignores_interleaved_workspace_marker(self):
        text=('DESKTOP_APPS|READY|SimpleX+NexaWal+Ladybird|static-disposable\n'
              'DESKTOP|WORKSPACE_REDESKTOP_SHELL|READY|2560x1600\n'
              'SLINT|FRAME_COPY_RAM_V1\nSLINT|FRAME_COPY_RAM_V1\n')
        self.assertTrue(cpu_serial_ready(text))
    def test_cpu_readiness_requires_app_and_presented_frames(self):
        self.assertFalse(cpu_serial_ready('DESKTOP_APPS|READY|Ladybird\nSLINT|FRAME_COPY_RAM_V1\n'))
        self.assertFalse(cpu_serial_ready('SLINT|FRAME_COPY_RAM_V1\n'*2))

    def test_native_ladybird_presented_page_is_cpu_readiness_fallback(self):
        self.assertTrue(cpu_serial_ready(
            'BROWSER|READY|interactive-local-forms\n'
            'BROWSER|FRAME-PUBLISHED|rgb888\n'))
        self.assertTrue(cpu_serial_ready(
            'BROWSER|READY|interactive'
            'BROWSER|FRAME-PUBLISHED|rgb888\n'))
        self.assertFalse(cpu_serial_ready(
            'BROWSER|FRAME-PUBLISHED|rgb888\n'))
        self.assertFalse(cpu_serial_ready(
            'BROWSER|READY|interactive-local-forms\n'))
    def test_serial_ready_avoids_slow_qmp_memory_probe(self):
        class SlowQmp:
            def send(self, command, arguments):
                raise RuntimeError('QMP command timed out: pmemsave')
        text=('BROWSER|READY|interactive-local-forms\n'
              'BROWSER|FRAME-PUBLISHED|rgb888\n')
        self.assertEqual(cpu_boot_readiness(SlowQmp(),Path('.'),text,True),
                         {'source':'serial-ready','browser':True})
    def test_transient_qmp_failure_keeps_cpu_boot_polling(self):
        class SlowQmp:
            def send(self, command, arguments):
                raise RuntimeError('QMP command timed out: pmemsave')
        self.assertIsNone(cpu_boot_readiness(SlowQmp(),Path('.'),'booting',True))
    def test_cpu_serial_poll_without_qmp_is_not_ready_yet(self):
        self.assertIsNone(cpu_boot_readiness(None,Path('.'),'booting',True,0x59a00000))
    def test_utm_start_timeout_recognizes_only_matching_qemu_process(self):
        listing=('123 /Applications/UTM.app/qemu-aarch64-softmmu -uuid '
                 'C22F77E9-3015-43E8-B217-D4F6B3DDA251\n'
                 '124 /Applications/UTM.app/qemu-aarch64-softmmu -uuid '
                 'OTHER-VM\n')
        self.assertTrue(qemu_process_has_vm_uuid('C22F77E9-3015-43E8-B217-D4F6B3DDA251',listing))
        self.assertFalse(qemu_process_has_vm_uuid('MISSING',listing))
    def test_cpu_shared_readiness_uses_stable_ladybird_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            header=struct.pack('<7I',2,1120,1040,3360,1,0,1040)
            frame_address=0x59a00000
            memory={0x5fbb0000:struct.pack('<Q',APP_MAGIC),
                    0x5fbb2000:struct.pack('<Q',APP_MAGIC),
                    frame_address:header}
            self.assertTrue(cpu_shared_ready(self.FakeQmp(memory),Path(directory),True,frame_address))
            self.assertTrue(cpu_shared_ready(self.FakeQmp(memory),Path(directory),False))
            memory[frame_address]=struct.pack('<7I',3,1120,1040,3360,1,0,1040)
            self.assertFalse(cpu_shared_ready(self.FakeQmp(memory),Path(directory),True,frame_address))
            memory[frame_address]=header[:12]+struct.pack('<I',3359)+header[16:]
            self.assertFalse(cpu_shared_ready(self.FakeQmp(memory),Path(directory),True,frame_address))
    def test_browser_surface_address_tracks_composed_report(self):
        with tempfile.TemporaryDirectory() as directory:
            report=Path(directory)/'report.txt'
            report.write_text("Page(2 MiB): 'frame_mr_gpu_client_data_000000007' @ 0x000059400000\n"
                              "Page(2 MiB): 'frame_mr_browser_frame_000000000' @ 0x000059a00000\n")
            self.assertEqual(browser_frame_address_from_report(report),0x59a00000)
    def test_zero_partial_or_torn_publication_is_not_ready(self):
        for field,value in ((0,0),(0,3),(2,1),(9,0),(10,0),(13,0)):
            gpu=self.state();gpu[field]=value
            self.assertFalse(ready(gpu,gpu[0],APP_MAGIC,APP_MAGIC))
        self.assertFalse(ready(self.state(),6,APP_MAGIC,APP_MAGIC))
        self.assertFalse(ready(self.state(),4,0,APP_MAGIC))
        self.assertFalse(ready(self.state(),4,APP_MAGIC,0))
    def test_one_reply_reader_and_lock_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'monitor';os.mkfifo(str(path)+'.out')
            first=QmpPipe(path)
            try:
                with self.assertRaisesRegex(RuntimeError,'another client'):QmpPipe(path)
            finally:first.close()
            first.close() # cleanup paths may close an already released client
            second=QmpPipe(path);second.close()

if __name__=='__main__':unittest.main()
