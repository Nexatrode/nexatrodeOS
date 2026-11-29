#!/usr/bin/env python3
"""Compose only the diskless VM profile and bind it to its current inputs."""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
from vm_contract import SYSTEM,validate
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def files(d):return {str(p.relative_to(d)):sha(p) for p in sorted(d.rglob('*')) if p.is_file() and '__pycache__' not in str(p)}
def main():
    s=ROOT/'build/ladybird-native-vm';assert (s/'.disposable-build').is_file()
    base=json.loads((ROOT/'build/ladybird-native/build.json').read_text())
    sdk=next(Path(p).parent.parent for p in base['runtime_inputs'] if p.endswith('/bin/microkit'))
    validate(SYSTEM);(s/'probe.system').write_text(SYSTEM)
    # TLS has one native instance, initialized before static constructors.
    headers=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-readelf','--program-headers',str(s/'libjs_vm.elf')],text=True)
    tls=next(line.split() for line in headers.splitlines() if line.strip().startswith('TLS'))
    assert int(tls[-1],16)<=16 and int(tls[5],16)<=65536-16
    env=dict(os.environ,MICROKIT_SDK=str(sdk))
    with (s/'compose.log').open('w') as f:
        subprocess.run([str(sdk/'bin/microkit'),str(s/'probe.system'),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(s),'-o',str(s/'loader.img'),'-r',str(s/'report.txt')],env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
    prep=json.loads((s/'preparation.json').read_text())
    assert files(s/'source')==prep['original'],'pristine source snapshot changed'
    # Retain licenses with the experimental artifacts, including Rust dependencies.
    licenses=s/'licenses';licenses.mkdir(exist_ok=True)
    for p in (ROOT/'build/ladybird-native/licenses').iterdir():
        if p.is_file():shutil.copyfile(p,licenses/p.name)
    for name,p in [('tommath.txt',s/'dependencies/tommath/LICENSE'),('simdjson.txt',s/'dependencies/simdjson/LICENSE'),('simdjson-MIT.txt',s/'dependencies/simdjson/LICENSE-MIT'),('Unicode-ICU.txt',s/'dependencies/unicode/LICENSE')]:shutil.copyfile(p,licenses/name)
    metadata=json.loads(subprocess.check_output(['cargo','+nightly-2026-09-25','metadata','--offline','--locked','--format-version','1','--manifest-path',str(s/'port/Cargo.toml')],text=True))
    rust_licenses={}
    for package in metadata['packages']:
        if not package['source']:continue
        path=Path(package['manifest_path']).parent
        for p in path.iterdir():
            if p.is_file() and (p.name.upper().startswith(('LICENSE','COPYING','NOTICE')) or p.name=='COPYRIGHT'):
                name=package['name']+'-'+package['version']+'-'+p.name;shutil.copyfile(p,licenses/name);rust_licenses[name]=sha(p)
    (licenses/'rust-packages.json').write_text(json.dumps([dict(name=p['name'],version=p['version'],license=p.get('license'),source=p['source']) for p in metadata['packages'] if p['source']],indent=2)+'\n')
    toolchain=Path(subprocess.check_output(['rustc','+nightly-2026-09-25','--print','sysroot'],text=True).strip())
    rust_notices=toolchain/'share/doc/rust/licenses'
    assert rust_notices.is_dir(),'Rust runtime license notices are required'
    for p in rust_notices.rglob('*'):
        if p.is_file():shutil.copyfile(p,licenses/('rust-runtime-'+str(p.relative_to(rust_notices)).replace('/','_')))
    objects=[Path(p) for name in ('cpp-status.json','support-status.json') for p in json.loads((s/name).read_text())['objects']]
    build_inputs={str(p):sha(p) for p in objects+[p.with_suffix('.command.json') for p in objects]}
    build_inputs[json.loads((s/'link-command.json').read_text())[0]]=sha(Path(json.loads((s/'link-command.json').read_text())[0]))
    for item in json.loads((s/'link-command.json').read_text()):
        p=Path(item)
        if p.is_absolute() and p.suffix in ('.o','.a') and p.is_file():build_inputs[str(p)]=sha(p)
    for name in ('platform-vm.cpp','random-native.cpp','unicode-identifiers.cpp','unsupported.S','unicode-normalization-tests.cpp','unicode-reference.json','normalization-tests.json','icu-header-inputs.json'):
        build_inputs[str(s/name)]=sha(s/name)
    for p in [s/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a',s/'simdjson-native.o',s/'libtommath-native.a',s/'vm_runtime.c.o',s/'vm_entry.S.o',s/'unsupported.S.o',s/'native-vm.ld',s/'link-command.json',s/'dependency-commands.json',s/'rust-command.json',s/'cpp-header-inputs.json',s/'support-header-inputs.json',s/'aarch64-nexatrode.json',s/'icu-commands.json',s/'unicode-bindings.json',s/'icu-data.S']:
        build_inputs[str(p)]=sha(p)
    for directory in (s/'dependencies',s/'llvm-abi',s/'generated',licenses):
        build_inputs.update({str(directory/n):h for n,h in files(directory).items()})
    m=dict(upstream_commit=prep['upstream_commit'],upstream_archive_sha256=prep['upstream_archive_sha256'],scope='Native ICU Unicode and broader LibJS suite; Intl formatting remains fail-stop; not a browser',denial_test=json.loads((s/'support-status.json').read_text())['denial_test'],saved_data_used=False,network=False,storage=False,
           compiler_version=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/clang++','--version'],text=True).splitlines()[0],rust_version=subprocess.check_output(['rustc','+nightly-2026-09-25','--version'],text=True).strip(),
           upstream_files=prep['original'],ported_files=files(s/'port'),port_sources={str(p.relative_to(ROOT)):sha(p) for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in str(p)},
           runtime_inputs={p:sha(Path(p)) for p in base['runtime_inputs']},
           build_inputs=build_inputs,
           artifacts={p.name:sha(p) for p in (s/'libjs_vm.elf',s/'loader.img',s/'probe.system')})
    (s/'build.json').write_text(json.dumps(m,indent=2)+'\n');print('PASS composed diskless native LibJS VM')
if __name__=='__main__':main()
