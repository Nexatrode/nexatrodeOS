#!/usr/bin/env python3
"""Build and run the session-cookie probe in a diskless UTM runtime."""
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'build/ladybird-tokenizer-candidate'
STAGE = ROOT / 'build/ladybird-cookie-runtime'
INVENTORY = BASE / 'cookie-inventory'
sys.path.insert(0, str(ROOT / 'experiments/ladybird-native-fragments'))
from runtime_utm import command, validate_command, prepare_launcher, clean_bundle, registry_has, FRAMEWORKS, ENGINE, QmpPipe
from driver import Driver


def main():
    STAGE.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(ROOT / 'experiments/ladybird-native-network-next/cookie_port_probe.py')], check=True)
    painter = (BASE / 'painter.cpp').read_text()
    marker = 'NativeWindow::install_jobs(doc.vm());active_document=&doc;enabled=true;load_page(0,false);printf("BROWSER|READY|interactive-local-forms\\n");'
    assert painter.count(marker) == 1
    painter = 'extern "C" bool native_cookie_runtime_probe();\n' + painter.replace(marker, 'native_cookie_runtime_probe();' + marker)
    (STAGE / 'painter.cpp').write_text(painter)
    for name, source, command_file in (
        ('painter', STAGE / 'painter.cpp', ROOT / 'build/ladybird-native-network-next/painter.command.json'),
        ('CookieRuntimeProbe', ROOT / 'experiments/ladybird-native-network-next/cookie_runtime_probe.cpp', ROOT / 'build/ladybird-native-fragments/HTMLParser.command.json'),
    ):
        cmd = json.loads(command_file.read_text())
        cmd[1:1] = ['-I', str(INVENTORY), '-I', str(BASE)]
        for flag, path in (('-MF', STAGE / (name + '.d')), ('-c', source), ('-o', STAGE / (name + '.o'))):
            cmd[cmd.index(flag) + 1] = str(path)
        with (STAGE / (name + '.log')).open('w') as log:
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
    link = json.loads((BASE / 'link-command.json').read_text())
    original = str(BASE / 'painter.o')
    assert link.count(original) == 1
    link = [str(STAGE / 'painter.o') if arg == original else arg for arg in link]
    original_url = str(ROOT / 'build/ladybird-native-layout/objects/LibURL_URL.cpp.o')
    assert link.count(original_url) == 1
    link = [str(INVENTORY / 'URL.o') if arg == original_url else arg for arg in link]
    original_suffix = str(ROOT / 'build/ladybird-native-window/PublicSuffix.o')
    assert link.count(original_suffix) == 1
    link = [str(INVENTORY / 'PublicSuffix.o') if arg == original_suffix else arg for arg in link]
    link[link.index('-o') + 1] = str(STAGE / 'libweb_probe.elf')
    link.extend(str(INVENTORY / (name + '.o')) for name in ('ParsedCookie', 'CookieJar'))
    link.append(str(STAGE / 'CookieRuntimeProbe.o'))
    with (STAGE / 'link.log').open('w') as log:
        subprocess.run(link, check=True, stdout=log, stderr=subprocess.STDOUT)
    for elf in BASE.glob('*.elf'):
        if elf.name != 'libweb_probe.elf':
            shutil.copyfile(elf, STAGE / elf.name)
    shutil.copyfile(BASE / 'input.system', STAGE / 'input.system')
    manifest = json.loads((ROOT / 'build/ladybird-native-fragments/build.json').read_text())
    sdk = next(Path(p).parent.parent for p in manifest['inputs'] if p.endswith('/bin/microkit'))
    compose = [str(sdk / 'bin/microkit'), str(STAGE / 'input.system'), '--board', 'qemu_virt_aarch64_el1', '--config', 'smp-debug', '--search-path', str(STAGE), '-o', str(STAGE / 'loader.img'), '-r', str(STAGE / 'report.txt')]
    with (STAGE / 'compose.log').open('w') as log:
        subprocess.run(compose, env=dict(os.environ, MICROKIT_SDK=str(sdk)), check=True, stdout=log, stderr=subprocess.STDOUT)
    tag = str(uuid.uuid4()).upper()
    assert not registry_has(tag)
    bundle = STAGE / ('Runtime-' + tag)
    bundle.mkdir()
    data = bundle / 'boot-1'
    data.mkdir()
    for suffix in ('.in', '.out'):
        os.mkfifo(str(data / 'monitor') + suffix, 0o600)
    shutil.copyfile(STAGE / 'loader.img', bundle / 'loader.img')
    launcher = prepare_launcher(STAGE)
    args = command(launcher, ENGINE, bundle, tag, 1)
    validate_command(args, launcher, ENGINE, bundle, tag, 1)
    process = None
    q = None
    result = dict(passed=False, saved_data_used=False, storage=False, regular_vm_touched=False, pixel_wifi_touched=False)
    try:
        with (STAGE / 'runtime.log').open('w') as log:
            process = subprocess.Popen(args, env=dict(os.environ, DYLD_FRAMEWORK_PATH=str(FRAMEWORKS)), stdout=log, stderr=subprocess.STDOUT)
            q = QmpPipe(data / 'monitor')
            q.connect()
            d = Driver(q, data / 'trace.log', STAGE, 1, {'checks': [], 'scanout_sha256': {}})
            d.wait(r'COOKIE-PROBE\|complete\|ok=[01]', 0, 120)
            d.wait(r'BROWSER\|READY\|interactive-local-forms', 0, 120)
            trace = (data / 'trace.log').read_text(errors='replace')
            assert 'COOKIE-PROBE|' in trace and '|ok=0' not in '\n'.join(line for line in trace.splitlines() if 'COOKIE-PROBE|' in line)
            (STAGE / 'trace.log').write_text(trace)
            result['passed'] = True
    finally:
        if process and process.poll() is None:
            if q:
                try: q.send('quit')
                except Exception: pass
            try: process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if (data / 'trace.log').exists():
            shutil.copyfile(data / 'trace.log', STAGE / 'trace.log')
        clean_bundle(STAGE, bundle, tag, [process] if process else [])
        result['disposable_fixture_deleted'] = not bundle.exists()
        (STAGE / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print('PASS cookie runtime probe')


if __name__ == '__main__':
    main()
