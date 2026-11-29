#!/usr/bin/env python3
"""Prepare LibWeb's real Rust HTML tree builder in a separate disposable stage."""
import hashlib,importlib.util,json,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    vm=ROOT/'build/ladybird-native-vm';m=json.loads((vm/'build.json').read_text())
    assert m['saved_data_used'] is m['network'] is m['storage'] is False
    for name,h in m['ported_files'].items():assert sha(vm/'port'/name)==h,name
    s=ROOT/'build/ladybird-native-web';assert not s.exists() or (s/'.disposable-build').is_file()
    s.mkdir(exist_ok=True);(s/'.disposable-build').touch()
    port=s/'port'
    if port.exists():shutil.rmtree(port)
    shutil.copytree(vm/'port',port)
    cargo=port/'Cargo.toml';cargo.write_text(cargo.read_text().replace('"rust-compat"]','"rust-compat","Libraries/LibWeb/HTML/Parser/Rust"]'))
    root=port/'Libraries/LibJS/Rust';p=root/'Cargo.toml';p.write_text(p.read_text().replace('[dependencies]','[dependencies]\nlibweb_html_tokenizer={path="../../LibWeb/HTML/Parser/Rust"}'))
    p=root/'src/lib.rs';p.write_text(p.read_text().replace('extern crate libregex_rust;','extern crate libregex_rust;\nextern crate libweb_html_tokenizer;'))
    shutil.copyfile(HERE/'web-Cargo.lock',port/'Cargo.lock')
    html=port/'Libraries/LibWeb/HTML/Parser/Rust';p=html/'Cargo.toml';p.write_text(p.read_text().replace('[build-dependencies]','[dependencies]\nstd={package="nexatrode-libjs-std",path="../../../../../rust-compat"}\n\n[build-dependencies]'))
    spec=importlib.util.spec_from_file_location('vm_prepare',ROOT/'experiments/ladybird-native/vm_prepare.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    for p in (html/'src').rglob('*.rs'):
        text=p.read_text();at=mod.injection_offset(text);prefix='#[allow(unused_imports)]\nuse std::prelude::*;\n'
        if p==html/'src/lib.rs':prefix='#[macro_use]\nextern crate alloc;\n#[macro_use]\nextern crate std;\n'+prefix
        text=text[:at]+prefix+text[at:]
        if p==html/'src/lib.rs':text='#![no_std]\n'+text
        p.write_text(text)
    shutil.copyfile(vm/'aarch64-nexatrode.json',s/'aarch64-nexatrode.json')
    (s/'preparation.json').write_text(json.dumps(dict(upstream_commit=m['upstream_commit'],base_build_manifest_sha256=sha(vm/'build.json'),saved_data_used=False,scope='Real LibWeb Rust HTML tree builder with bounded experimental tree host; not upstream Web::DOM',port={str(p.relative_to(port)):sha(p) for p in port.rglob('*') if p.is_file()}),indent=2)+'\n')
    print('Prepared isolated LibWeb HTML tree builder')
if __name__=='__main__':main()
