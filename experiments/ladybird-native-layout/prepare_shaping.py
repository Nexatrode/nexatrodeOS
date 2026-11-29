#!/usr/bin/env python3
"""Fork the immutable native Rust runtime; add a memory-only shaping backend."""
import shutil
from prepare import ROOT,HERE,STAGE
def main():
    port=STAGE/'port'
    if not port.exists():
        shutil.copytree(ROOT/'build/ladybird-native-document/port',port,ignore=shutil.ignore_patterns('target','__pycache__'))
    shutil.copytree(HERE/'shaping',port/'native-shaping',dirs_exist_ok=True)
    p=port/'Cargo.toml';s=p.read_text()
    if '"native-shaping"' not in s:s=s.replace('"native-fonts"]','"native-fonts","native-shaping"]')
    p.write_text(s)
    p=port/'Libraries/LibJS/Rust/Cargo.toml';s=p.read_text()
    if 'nexatrode-layout-shaping' not in s:s=s.replace('[dependencies]','[dependencies]\nnexatrode-layout-shaping={path="../../../native-shaping"}')
    p.write_text(s)
    p=port/'Libraries/LibJS/Rust/src/lib.rs';s=p.read_text()
    if 'extern crate nexatrode_layout_shaping;' not in s:s+='\nextern crate nexatrode_layout_shaping;\n'
    p.write_text(s)
    shutil.copyfile(ROOT/'build/ladybird-native-document/aarch64-nexatrode.json',STAGE/'aarch64-nexatrode.json')
    if (HERE/'runtime-Cargo.lock').exists():shutil.copyfile(HERE/'runtime-Cargo.lock',port/'Cargo.lock')
if __name__=='__main__':main()
