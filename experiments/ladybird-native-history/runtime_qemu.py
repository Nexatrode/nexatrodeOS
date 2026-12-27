#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Run the diskless history fixture through UTM's QEMU engine without UTM UI."""
import json
import os
import plistlib
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from prepare import STAGE, sha
from exercise import exercise
from fixture_server import serving
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
from utm_vault_key_storage import QmpPipe

FRAMEWORKS = Path('/Applications/UTM.app/Contents/Frameworks')
ENGINE = FRAMEWORKS / 'qemu-aarch64-softmmu.framework/Versions/A/qemu-aarch64-softmmu'
SOURCE_LAUNCHER = Path('/Applications/UTM.app/Contents/XPCServices/QEMUHelper.xpc/Contents/MacOS/QEMULauncher.app/Contents/MacOS/QEMULauncher')
CACHE = Path.home() / 'Library/Containers/com.utmapp.UTM/Data/Library/Caches/qemu'


def main():
    mode = os.environ.get('LADYBIRD_HISTORY_RUNTIME_MODE', 'api')
    mode_flags = {
        'api': 'LADYBIRD_SITE_HISTORY_API_ONLY',
        'navigation': 'LADYBIRD_HISTORY_NAV_ONLY',
        'focus': 'LADYBIRD_HISTORY_FOCUS_ONLY',
        'full-candidate': 'LADYBIRD_HISTORY_FULL_API_ONLY',
        'full': None,
    }
    if mode not in mode_flags:
        raise ValueError(f'unknown Ladybird history runtime mode: {mode}')
    # Do not leave a prior successful result beside a failed rerun: the result
    # file is evidence for this invocation only.
    for stale in ('runtime-qemu-result.json', 'runtime-qemu-interaction.json',
                  'runtime-qemu-error.txt', 'runtime-qemu-trace-failed.log'):
        (STAGE / stale).unlink(missing_ok=True)
    tag = str(uuid.uuid4()).upper()
    bundle = STAGE / ('Runtime-' + tag)
    bundle.mkdir(parents=True, exist_ok=False)
    runtime = bundle / 'boot-1'
    runtime.mkdir()
    process = None
    qmp = None
    fixture_context = None
    try:
        manifest = json.loads((STAGE / 'build.json').read_text())
        assert manifest['saved_data_used'] is False
        assert manifest['storage'] is False
        assert manifest['regular_vm_touched'] is False
        assert manifest['pixel_wifi_touched'] is False
        assert sha(STAGE / 'loader.img') == manifest['artifacts']['loader.img']
        shutil.copy2(STAGE / 'loader.img', bundle / 'loader.img')

        launcher = bundle / 'QEMULauncher'
        shutil.copy2(SOURCE_LAUNCHER, launcher)
        entitlements = bundle / 'entitlements.plist'
        entitlements.write_bytes(plistlib.dumps({
            'com.apple.security.hypervisor': True,
            'com.apple.security.cs.allow-jit': True,
        }))
        subprocess.run(['codesign', '--force', '--sign', '-', '--entitlements', str(entitlements), str(launcher)], check=True, capture_output=True)
        subprocess.run(['codesign', '--verify', str(launcher)], check=True, capture_output=True)

        for suffix in ('.in', '.out'):
            os.mkfifo(str(runtime / 'monitor') + suffix, 0o600)
        name = 'NexatrodeOS Ladybird History Disposable ' + tag
        command = [
            str(launcher), str(ENGINE), '-L', str(CACHE), '-nodefaults',
            '-vga', 'none', '-nic', 'none', '-display', 'none',
            '-device', 'virtio-gpu-device', '-cpu', 'host', '-smp',
            'cpus=4,sockets=1,cores=4,threads=1', '-machine',
            'virt,virtualization=off,gic-version=3,kernel-irqchip=on',
            '-accel', 'hvf', '-m', '2048', '-audio', 'none', '-name', name,
            '-uuid', tag, '-global', 'virtio-mmio.force-legacy=false',
            '-device', f'loader,file={bundle}/loader.img,addr=0x70000000,cpu-num=0',
            '-serial', f'file:{runtime}/trace.log', '-qmp', f'pipe:{runtime}/monitor',
            '-device', 'virtio-keyboard-device,bus=virtio-mmio-bus.30,indirect_desc=off,event_idx=off',
            '-device', 'virtio-tablet-device,bus=virtio-mmio-bus.29,indirect_desc=off,event_idx=off',
            '-netdev', 'user,id=net0', '-device', 'virtio-net-device,netdev=net0,bus=virtio-mmio-bus.0',
            '-object', 'rng-random,id=rng0,filename=/dev/urandom',
            '-device', 'virtio-rng-device,rng=rng0,bus=virtio-mmio-bus.8',
        ]
        (STAGE / 'runtime-qemu-command.json').write_text(json.dumps(command, indent=2) + '\n')
        environment = dict(os.environ, DYLD_FRAMEWORK_PATH=str(FRAMEWORKS))
        for flag in ('LADYBIRD_SITE_HISTORY_API_ONLY', 'LADYBIRD_HISTORY_NAV_ONLY',
                     'LADYBIRD_HISTORY_FOCUS_ONLY', 'LADYBIRD_HISTORY_FULL_API_ONLY'):
            environment.pop(flag, None)
            os.environ.pop(flag, None)
        if mode_flags[mode]:
            environment[mode_flags[mode]] = '1'
            os.environ[mode_flags[mode]] = '1'
        version = subprocess.run([str(launcher), str(ENGINE), '--version'], env=environment, capture_output=True, text=True, check=True, timeout=15)
        (STAGE / 'runtime-qemu-version.txt').write_text(version.stdout)
        # Keep the controlled HTTPS fixture alive for the entire guest run.
        # It binds only to host loopback; the guest reaches it via QEMU user
        # networking at 10.0.2.2 and the exact disposable fixture ports.
        fixture_context = serving(STAGE)
        fixture_context.__enter__()
        with (STAGE / 'runtime-qemu.log').open('w') as log:
            process = subprocess.Popen(command, env=environment, stdout=log, stderr=subprocess.STDOUT)
            try:
                raw_qmp = QmpPipe(runtime / 'monitor')
                raw_qmp.connect()
                qmp = raw_qmp
                result = exercise(qmp, runtime / 'trace.log', STAGE, 1)
                assert result['passed'], result
                (STAGE / 'runtime-qemu-interaction.json').write_text(json.dumps(result, indent=2) + '\n')
                print(f'PASS diskless UTM QEMU native History {mode} run', flush=True)
            except BaseException as error:
                if (runtime / 'trace.log').exists():
                    shutil.copy2(runtime / 'trace.log', STAGE / 'runtime-qemu-trace-failed.log')
                (STAGE / 'runtime-qemu-error.txt').write_text(repr(error) + '\n')
                raise
            finally:
                if process.poll() is None:
                    if qmp:
                        try:
                            qmp.send('quit')
                        except Exception:
                            pass
                    try:
                        process.wait(timeout=20)
                    except subprocess.TimeoutExpired:
                        process.terminate()
                        try:
                            process.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=10)
                if qmp:
                    qmp.close()
        assert process.returncode == 0, (process.returncode, (STAGE / 'runtime-qemu.log').read_text()[-3000:])
        (STAGE / 'runtime-qemu-result.json').write_text(json.dumps({
            'passed': True,
            'runtime_only': True,
            'utm_application_used': False,
            'utm_registered': False,
            'storage': False,
            'saved_data_used': False,
            'regular_vm_touched': False,
            'pixel_wifi_touched': False,
            'fixture_uuid': tag,
            'test_mode': mode,
            'interaction_checks': result.get('checks', []),
            'qemu_version': version.stdout.strip(),
            'process_exit_code': process.returncode,
        }, indent=2) + '\n')
    finally:
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
        if qmp:
            qmp.close()
        if fixture_context:
            fixture_context.__exit__(None, None, None)
        assert process is None or process.poll() is not None, 'refusing to remove live fixture'
        shutil.rmtree(bundle)
        assert not bundle.exists()


if __name__ == '__main__':
    main()
