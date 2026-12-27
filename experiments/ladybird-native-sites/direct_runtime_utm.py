#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Run the disposable native-sites guest on UTM's QEMU runtime without app automation."""
import argparse
import json
import os
import plistlib
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from prepare import HERE, ROOT, STAGE, sha
from contract import validate
from exercise import exercise
from fixture_server import serving

sys.path.insert(0, str(ROOT / 'tests'))
from utm_vault_key_storage import QmpPipe

FRAMEWORKS = Path('/Applications/UTM.app/Contents/Frameworks')
ENGINE = FRAMEWORKS / 'qemu-aarch64-softmmu.framework/Versions/A/qemu-aarch64-softmmu'
SOURCE_LAUNCHER = Path('/Applications/UTM.app/Contents/XPCServices/QEMUHelper.xpc/Contents/MacOS/QEMULauncher.app/Contents/MacOS/QEMULauncher')
CACHE = Path.home() / 'Library/Containers/com.utmapp.UTM/Data/Library/Caches/qemu'
REPORT = STAGE / 'validation-direct-runtime.json'


def prepare_launcher():
    tools = STAGE / 'runtime-tools'
    tools.mkdir(exist_ok=True)
    launcher = tools / 'QEMULauncher'
    shutil.copy2(SOURCE_LAUNCHER, launcher)
    entitlements = tools / 'entitlements.plist'
    entitlements.write_bytes(plistlib.dumps({
        'com.apple.security.hypervisor': True,
        'com.apple.security.cs.allow-jit': True,
    }))
    subprocess.run(['codesign', '--force', '--sign', '-', '--entitlements', str(entitlements), str(launcher)], check=True, capture_output=True)
    subprocess.run(['codesign', '--verify', str(launcher)], check=True, capture_output=True)
    return launcher


def command(launcher, bundle, tag, boot):
    data = bundle / f'boot-{boot}'
    return [
        str(launcher), str(ENGINE), '-L', str(CACHE), '-nodefaults', '-vga', 'none',
        '-nic', 'none', '-display', 'none', '-device', 'virtio-gpu-device',
        '-cpu', 'host', '-smp', 'cpus=4,sockets=1,cores=4,threads=1',
        '-machine', 'virt,virtualization=off,gic-version=3,kernel-irqchip=on',
        '-accel', 'hvf', '-m', '2048', '-audio', 'none',
        '-name', f'NexatrodeOS Ladybird Native Sites Disposable {tag}', '-uuid', tag,
        '-global', 'virtio-mmio.force-legacy=false',
        '-device', f'loader,file={bundle}/loader.img,addr=0x70000000,cpu-num=0',
        '-serial', f'file:{data}/trace.log', '-qmp', f'pipe:{data}/monitor',
        '-device', 'virtio-keyboard-device,bus=virtio-mmio-bus.30,indirect_desc=off,event_idx=off',
        '-device', 'virtio-tablet-device,bus=virtio-mmio-bus.29,indirect_desc=off,event_idx=off',
        '-netdev', 'user,id=net0', '-device', 'virtio-net-device,netdev=net0,bus=virtio-mmio-bus.0',
        '-object', 'rng-random,id=rng0,filename=/dev/urandom', '-device', 'virtio-rng-device,rng=rng0,bus=virtio-mmio-bus.8',
    ]


def clean_bundle(bundle, tag, processes):
    assert str(uuid.UUID(tag)).upper() == tag
    assert bundle.absolute() == STAGE.absolute() / ('Runtime-' + tag) and not bundle.is_symlink()
    assert all(process.poll() is not None for process in processes), 'refusing to delete a live guest'
    shutil.rmtree(bundle)
    assert not bundle.exists()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--boots', type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    result = dict(
        passed=False, runtime_only=True, qmp_only=True, utm_application_used=False, utm_registered=False,
        saved_data_used=False, storage=False, network=True, certificate_verification=True,
        regular_vm_touched=False, pixel_wifi_touched=False, boots=[], process_cleanup=[],
        harness_sha256=sha(Path(__file__)),
    )
    REPORT.write_text(json.dumps(result, indent=2) + '\n')
    bundle = None
    processes = []
    try:
        manifest = json.loads((STAGE / 'build.json').read_text())
        assert all(manifest[key] is False for key in ('saved_data_used', 'storage', 'regular_vm_touched', 'pixel_wifi_touched'))
        assert manifest['network'] and manifest['certificate_verification']
        for group in ('inputs', 'port_sources'):
            for path, digest in manifest[group].items():
                assert sha(Path(path)) == digest, path
        for name, digest in manifest['artifacts'].items():
            assert sha(STAGE / name) == digest, name
        validate((STAGE / 'input.system').read_text())
        assert ENGINE.is_file() and SOURCE_LAUNCHER.is_file() and CACHE.is_dir()

        launcher = prepare_launcher()
        tag = str(uuid.uuid4()).upper()
        bundle = STAGE / ('Runtime-' + tag)
        bundle.mkdir()
        shutil.copy2(STAGE / 'loader.img', bundle / 'loader.img')
        result.update(uuid=tag, bundle=str(bundle), runtime_identity={
            'engine': str(ENGINE), 'engine_sha256': sha(ENGINE),
            'launcher': str(launcher), 'launcher_sha256': sha(launcher),
            'source_launcher': str(SOURCE_LAUNCHER), 'source_launcher_sha256': sha(SOURCE_LAUNCHER),
        }, loader_sha256=sha(STAGE / 'loader.img'), build_manifest_sha256=sha(STAGE / 'build.json'))
        (STAGE / 'config-direct-runtime.plist').write_bytes(plistlib.dumps({
            'RuntimeOnly': True,
            'System': {'Architecture': 'aarch64', 'CPUCount': 4, 'MemorySize': 2048, 'Hypervisor': True},
            'Drive': [], 'Network': [], 'Sharing': {'ClipboardSharing': False, 'DirectoryShareMode': 'None', 'UsbSharing': False},
        }))
        env = dict(os.environ, DYLD_FRAMEWORK_PATH=str(FRAMEWORKS))
        version = subprocess.run([str(launcher), str(ENGINE), '--version'], env=env, capture_output=True, text=True, check=True, timeout=10)
        result['runtime_version'] = version.stdout.strip()
        REPORT.write_text(json.dumps(result, indent=2) + '\n')

        with serving(STAGE):
            for boot in range(1, args.boots + 1):
                data = bundle / f'boot-{boot}'
                data.mkdir()
                for suffix in ('.in', '.out'):
                    os.mkfifo(str(data / 'monitor') + suffix, 0o600)
                args_vector = command(launcher, bundle, tag, boot)
                (STAGE / f'direct-runtime-command-{boot}.json').write_text(json.dumps(args_vector, indent=2) + '\n')
                log_path = STAGE / f'direct-runtime-boot-{boot}.log'
                with log_path.open('w') as log:
                    process = subprocess.Popen(args_vector, env=env, stdout=log, stderr=subprocess.STDOUT)
                    processes.append(process)
                    qmp = None
                    try:
                        qmp = QmpPipe(data / 'monitor')
                        qmp.connect()
                        # This harness never opens the UTM console: all input,
                        # scanout and lifecycle control is through QMP. Mark
                        # that explicitly so the shared guest tests do not
                        # reject a locked host console for a headless run.
                        evidence = exercise(qmp, data / 'trace.log', STAGE, boot, qmp_only=True)
                        assert evidence['passed'], evidence
                        result['boots'].append(evidence)
                        REPORT.write_text(json.dumps(result, indent=2) + '\n')
                        print(f'PASS direct UTM QEMU cold boot {boot}: {len(evidence["checks"])} interaction groups', flush=True)
                    finally:
                        if process.poll() is None:
                            if qmp:
                                try:
                                    qmp.send('quit')
                                except Exception:
                                    pass
                            try:
                                process.wait(timeout=15)
                            except subprocess.TimeoutExpired:
                                process.terminate()
                                try:
                                    process.wait(timeout=10)
                                except subprocess.TimeoutExpired:
                                    process.kill()
                                    process.wait(timeout=10)
                        if qmp:
                            qmp.close()
                        if (data / 'trace.log').exists():
                            shutil.copy2(data / 'trace.log', STAGE / f'direct-runtime-trace-{boot}.log')
                        result['process_cleanup'].append({
                            'boot': boot, 'pid': process.pid, 'exited': process.poll() is not None,
                            'exit_code': process.returncode,
                        })
                        REPORT.write_text(json.dumps(result, indent=2) + '\n')
                    assert process.returncode == 0, (process.returncode, log_path.read_text()[-3000:])
        result['passed'] = True
    except BaseException as error:
        result['error_type'] = type(error).__name__
        result['error'] = str(error)
        # Retain the disposable guest trace on failure so a missed page-level
        # callback can be diagnosed after the temporary QEMU bundle is removed.
        failed_trace = locals().get('data')
        if failed_trace is not None and (failed_trace / 'trace.log').is_file():
            shutil.copy2(failed_trace / 'trace.log', STAGE / 'direct-runtime-failed-trace.log')
        raise
    finally:
        try:
            if bundle:
                clean_bundle(bundle, result['uuid'], processes)
                result['disposable_fixture_deleted'] = True
        except BaseException as error:
            result['passed'] = False
            result['cleanup_error'] = str(error)
            raise
        finally:
            REPORT.write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
