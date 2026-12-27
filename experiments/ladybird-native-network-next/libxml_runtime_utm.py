#!/usr/bin/env python3
"""Run only the diskless, networkless XML fixture under UTM's QEMU runtime."""
import os
import plistlib
import shutil
import subprocess
import time
import uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'build/ladybird-libxml-runtime-probe'
ENGINE=Path('/Applications/UTM.app/Contents/Frameworks/qemu-aarch64-softmmu.framework/Versions/A/qemu-aarch64-softmmu')
SOURCE=Path('/Applications/UTM.app/Contents/XPCServices/QEMUHelper.xpc/Contents/MacOS/QEMULauncher.app/Contents/MacOS/QEMULauncher')
CACHE=Path.home()/'Library/Containers/com.utmapp.UTM/Data/Library/Caches/qemu'


def main():
    assert (STAGE/'loader.img').is_file()
    launcher=STAGE/'QEMULauncher'
    shutil.copy2(SOURCE,launcher)
    entitlements=STAGE/'entitlements.plist'
    entitlements.write_bytes(plistlib.dumps({'com.apple.security.hypervisor':True,'com.apple.security.cs.allow-jit':True}))
    subprocess.run(['codesign','--force','--sign','-','--entitlements',str(entitlements),str(launcher)],check=True,capture_output=True)
    trace=STAGE/'runtime-trace.log'
    trace.unlink(missing_ok=True)
    cmd=[str(launcher),str(ENGINE),'-L',str(CACHE),'-nodefaults','-vga','none','-nic','none',
         '-display','none','-cpu','host','-smp','cpus=4,sockets=1,cores=4,threads=1','-machine','virt,virtualization=off,gic-version=3,kernel-irqchip=on',
         '-accel','hvf','-m','2048','-audio','none','-name','NexatrodeOS XML Diskless Fixture',
         '-uuid',str(uuid.uuid4()),'-global','virtio-mmio.force-legacy=false',
         '-device',f'loader,file={STAGE}/loader.img,addr=0x70000000,cpu-num=0','-serial',f'file:{trace}']
    with (STAGE/'runtime.log').open('w') as log:
        process=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,
                                 env=dict(os.environ,DYLD_FRAMEWORK_PATH=str(ENGINE.parents[3])))
        try:
            deadline=time.monotonic()+45
            while time.monotonic()<deadline:
                output=trace.read_text(errors='replace') if trace.exists() else ''
                expected='XMLTREE|PASS|discard-failed-tree' if os.getenv('LADYBIRD_XML_WRAPPER_TEST') else 'XMLPROBE|PASS|diskless-deny-loader'
                if expected in output and (not os.getenv('LADYBIRD_SRI_TEST') or 'SRI|PASS|vectors-and-precedence' in output):
                    print('PASS diskless XML fixture');return
                if 'SRI|FAIL|' in output or 'XMLPROBE|FAIL|' in output or 'XMLWRAPPER|FAIL|' in output or 'XMLTREE|FAIL|' in output or 'LDR|ERROR' in output or process.poll() is not None:
                    raise RuntimeError(output[-2000:])
                time.sleep(.1)
            raise TimeoutError(output[-2000:])
        finally:
            if process.poll() is None:
                process.terminate()
                try: process.wait(timeout=5)
                except subprocess.TimeoutExpired: process.kill();process.wait()


if __name__=='__main__':main()
