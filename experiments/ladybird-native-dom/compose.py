#!/usr/bin/env python3
"""Compose only the isolated diskless native DOM/bindings profile."""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path
from generate import ROOT, STAGE

HERE = Path(__file__).resolve().parent
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def files(directory):
    return {str(p.relative_to(directory)): sha(p) for p in sorted(directory.rglob('*'))
            if p.is_file() and p.name != '.DS_Store' and '__pycache__' not in p.parts}

def main():
    assert (STAGE / '.disposable-build').is_file()
    web = ROOT / 'build/ladybird-native-web'
    base = json.loads((web / 'build.json').read_text())
    profile = json.loads((STAGE / 'profile.json').read_text())
    assert profile['base_manifest_sha256'] == sha(web / 'build.json')
    sdk = next(Path(p).parent.parent for p in base['inputs'] if p.endswith('/bin/microkit'))
    spec = importlib.util.spec_from_file_location('web_contract', ROOT / 'experiments/ladybird-native-web/contract.py')
    contract = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(contract)
    contract.validate(contract.SYSTEM)
    (STAGE / 'probe.system').write_text(contract.SYSTEM)
    headers = subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-readelf', '--program-headers', str(STAGE / 'libweb_probe.elf')], text=True)
    tls = next(line.split() for line in headers.splitlines() if line.strip().startswith('TLS'))
    assert int(tls[-1], 16) <= 16 and int(tls[5], 16) <= 65520
    with (STAGE / 'compose.log').open('w') as log:
        subprocess.run([str(sdk / 'bin/microkit'), str(STAGE / 'probe.system'), '--board', 'qemu_virt_aarch64_el1',
                        '--config', 'smp-debug', '--search-path', str(STAGE), '-o', str(STAGE / 'loader.img'),
                        '-r', str(STAGE / 'report.txt')], env=dict(os.environ, MICROKIT_SDK=str(sdk)),
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    licenses = STAGE / 'licenses'
    shutil.copytree(web / 'licenses', licenses, dirs_exist_ok=True)
    library = STAGE / 'source/Libraries/LibWeb'
    used = ['Bindings/PlatformObject.cpp', 'Bindings/InterfaceObject.cpp', 'Bindings/Intrinsics.cpp',
            'Bindings/HostDefined.cpp', 'WebIDL/AbstractOperations.cpp', 'WebIDL/Tracing.cpp',
            'DOM/NodeList.cpp', 'DOM/StaticNodeList.cpp']
    copyrights = sorted({line.strip(' /*\t') for name in used for line in (library / name).read_text()[:2500].splitlines()
                         if 'copyright' in line.lower()})
    (licenses / 'LibWeb-bindings-copyrights.txt').write_text('\n'.join(copyrights) + '\n')
    inputs = dict(base['inputs'])
    inputs[str(web / 'build.json')] = sha(web / 'build.json')
    for directory in ('source', 'generated', 'overlay', 'profile', 'runtime-objects', 'objects'):
        inputs.update({str(STAGE / directory / n): h for n, h in files(STAGE / directory).items()})
    for name in ('preparation.json', 'generation.json', 'profile.json', 'link-command.json'):
        inputs[str(STAGE / name)] = sha(STAGE / name)
    for arg in json.loads((STAGE / 'link-command.json').read_text()):
        p = Path(arg)
        if p.is_absolute() and p.is_file() and p.suffix in ('.a', '.o', '.ld'):
            inputs[str(p)] = sha(p)
    sources = {str(HERE / n): h for n, h in files(HERE).items()}
    for p in (ROOT / 'experiments/ladybird-native-web/probe.cpp', ROOT / 'experiments/ladybird-native-web/contract.py',
              ROOT / 'tests/ladybird_web_utm.py', ROOT / 'tests/ladybird_dom_utm.py',
              ROOT / 'tests/ladybird_dom_contract_test.py'):
        sources[str(p)] = sha(p)
    manifest = dict(upstream_commit=base['upstream_commit'],
        scope='Upstream generated WebIDL/PlatformObject and real DOM StaticNodeList; experimental Node/Document backing records remain',
        upstream_document_backend=False, saved_data_used=False, storage=False, network=False,
        denial_test=profile['denial_test'], denial_kind=profile['denial_kind'], port_sources=sources, ported_files={}, inputs=inputs,
        artifacts={p.name: sha(p) for p in (STAGE / 'libweb_probe.elf', STAGE / 'loader.img', STAGE / 'probe.system')},
        licenses=files(licenses))
    (STAGE / 'build.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('PASS composed diskless native WebIDL/DOM collection fixture')

if __name__ == '__main__':
    main()
