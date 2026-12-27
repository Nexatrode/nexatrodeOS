#!/usr/bin/env python3
"""Prepare a separate native Document stage from fingerprint-verified Page inputs."""
import hashlib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
STAGE=ROOT/'build/ladybird-native-document'
sys.path.insert(0,str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_tool
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    previous=ROOT/'build/ladybird-native-page';m=json.loads((previous/'build.json').read_text())
    assert m['saved_data_used'] is m['storage'] is m['network'] is False
    for key in ('port_sources','inputs'):
        for name,h in m[key].items():assert sha(resolve_pinned_tool(Path(name),h))==h,name
    assert not STAGE.exists() or (STAGE/'.disposable-build').is_file()
    STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
    for name in ('source','generated','support'):
        if not (STAGE/name).exists():shutil.copytree(previous/name,STAGE/name)
    port=STAGE/'port'
    if not port.exists():shutil.copytree(ROOT/'build/ladybird-native-web/port',port)
    assert (port/'.native-document-prepared').is_file() or sha(port/'Cargo.toml')==sha(ROOT/'build/ladybird-native-web/port/Cargo.toml')
    if not (port/'.native-document-prepared').exists():
        p=port/'Cargo.toml';p.write_text(p.read_text().replace('"Libraries/LibWeb/HTML/Parser/Rust"]','"Libraries/LibWeb/HTML/Parser/Rust","Libraries/LibURL/Rust","native-fonts"]'))
        shutil.copytree(HERE/'fonts',port/'native-fonts')
        p=port/'Libraries/LibJS/Rust/Cargo.toml';p.write_text(p.read_text().replace('[dependencies]','[dependencies]\nnexatrode-document-fonts={path="../../../native-fonts"}\nliburl_rust={path="../../LibURL/Rust",default-features=false}'))
        p=port/'Libraries/LibJS/Rust/src/lib.rs';p.write_text(p.read_text()+'\nextern crate nexatrode_document_fonts;\nextern crate liburl_rust;\n')
        url=port/'Libraries/LibURL/Rust';p=url/'Cargo.toml'
        p.write_text(p.read_text().replace('crate-type = ["staticlib"]','crate-type = ["rlib"]')
            .replace('[dependencies]','[dependencies]\nstd={package="nexatrode-libjs-std",path="../../../rust-compat"}')
            .replace('path = "../../LibRegex/Rust"','path = "../../LibRegex/Rust", default-features=false')
            .replace('path = "../../LibUnicode/Rust"','path = "../../LibUnicode/Rust", default-features=false'))
        sys.path.insert(0,str(ROOT/'experiments/ladybird-native'))
        import vm_prepare
        for p in (url/'src').rglob('*.rs'):
            text=p.read_text();at=vm_prepare.injection_offset(text)
            prefix='#[allow(unused_imports)]\nuse std::prelude::*;\n'
            if p.name=='lib.rs':prefix='#[macro_use]\nextern crate alloc;\n#[macro_use]\nextern crate std;\n'+prefix
            text=text[:at]+prefix+text[at:]
            if p.name=='lib.rs':text='#![no_std]\n'+text
            p.write_text(text)
        (port/'.native-document-prepared').touch()
    shutil.copytree(HERE/'fonts',port/'native-fonts',dirs_exist_ok=True)
    shim=port/'rust-compat/src/lib.rs'
    if 'pub use core::net;' not in shim.read_text():shim.write_text(shim.read_text()+'\npub use core::net;\n')
    shutil.copyfile(ROOT/'build/ladybird-native-web/aarch64-nexatrode.json',STAGE/'aarch64-nexatrode.json')
    assets=STAGE/'assets';assets.mkdir(exist_ok=True)
    generated_url=STAGE/'generated/LibURL';generated_url.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/'build/ladybird-native-dom/host-tools/Libraries/LibURL/PublicSuffixData.h',generated_url/'PublicSuffixData.h')
    for name in ('Roboto-Regular.ttf','Roboto-OFL.txt'):shutil.copyfile(ROOT/'experiments/slint-notes/assets/fonts'/name,assets/name)
    shutil.copyfile(HERE/'port-Cargo.lock',port/'Cargo.lock')
    subprocess.run(['cargo','+nightly-2026-09-25','metadata','--offline','--no-deps','--format-version','1','--manifest-path',str(port/'Cargo.toml')],stdout=subprocess.DEVNULL,check=True)
    (STAGE/'preparation.json').write_text(json.dumps(dict(upstream_commit=m['upstream_commit'],base_manifest_sha256=sha(previous/'build.json'),font_sha256=sha(assets/'Roboto-Regular.ttf'),saved_data_used=False,pixel_wifi_touched=False),indent=2)+'\n')
    print('PASS isolated native Document/font/URL preparation')
if __name__=='__main__':main()
