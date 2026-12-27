#!/usr/bin/env python3
"""Prepare an isolated, pinned LibJS VM port without changing the local checkout."""
import argparse,hashlib,io,json,re,shutil,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PIN='162412c81a44f37b9aa5686a431c1c5b0f9dd31c'

def injection_offset(text):
    # Keep copyright blocks, inner module docs and crate attributes before uses.
    block=False;offset=0
    for line in text.splitlines(keepends=True):
        s=line.strip()
        if block:
            if '*/' in s:block=False
        elif not s or s.startswith('//'):pass
        elif s.startswith('/*'):block='*/' not in s
        elif s.startswith('#!['):pass
        else:return offset
        offset+=len(line)
    return offset

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,default=Path.home()/'github/ladybird');a=p.parse_args()
    stage=ROOT/'build/ladybird-native-vm';assert not stage.exists() or (stage/'.disposable-build').is_file()
    stage.mkdir(exist_ok=True);(stage/'.disposable-build').touch()
    src=stage/'source'
    archive=None;archive_sha=None
    try:
        archive=subprocess.check_output(['git','-C',str(a.source.resolve()),'archive',PIN,'AK','Libraries','Meta/Generators','Cargo.toml','Cargo.lock','LICENSE'],stderr=subprocess.DEVNULL)
    except (subprocess.CalledProcessError,FileNotFoundError):
        # The source checkout may be absent after an upstream build has already
        # staged the pinned tree. Reuse that tree only when the recorded commit
        # and every file hash match; never substitute the current directory or
        # an unpinned source snapshot.
        previous=stage/'preparation.json'
        assert src.is_dir() and previous.is_file(), 'pinned Ladybird Git checkout and verified source snapshot are both unavailable'
        prior=json.loads(previous.read_text())
        assert prior.get('upstream_commit')==PIN and prior.get('saved_data_used') is False
        expected=prior['original'];archive_sha=prior['upstream_archive_sha256']
    else:
        with tarfile.open(fileobj=io.BytesIO(archive)) as t:
            expected={m.name:hashlib.sha256(t.extractfile(m).read()).hexdigest() for m in t if m.isfile()}
        archive_sha=hashlib.sha256(archive).hexdigest()
        if not src.exists():
            src.mkdir()
            with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(src,filter='data')
    assert {str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in src.rglob('*') if p.is_file()}==expected,'pristine upstream snapshot changed'
    # Work in a second snapshot: every compatibility edit is separately hashed.
    port=stage/'port'
    if port.exists():shutil.rmtree(port)
    shutil.copytree(src,port)
    shutil.copytree(HERE/'rust-compat',port/'rust-compat',ignore=shutil.ignore_patterns('target','__pycache__'))
    workspace='''[workspace]
members=["Libraries/LibJS/Rust","Libraries/LibUnicode/Rust","Libraries/LibRegex/Rust","rust-compat"]
exclude=["Libraries/LibJS/AsmIntGen"]
resolver="2"
[profile.release]
panic="abort"
[workspace.lints.clippy]
all="warn"
'''
    (port/'Cargo.toml').write_text(workspace)
    shutil.copyfile(HERE/'vm-Cargo.lock',port/'Cargo.lock')
    for name in ('LibJS','LibUnicode','LibRegex'):
        crate=port/'Libraries'/name/'Rust';manifest=crate/'Cargo.toml';text=manifest.read_text()
        text=text.replace('[dependencies]','[dependencies]\nstd = { package="nexatrode-libjs-std", path="../../../rust-compat" }')
        for dep in ('num-bigint','num-traits','num-integer','indexmap','foldhash'):
            text=re.sub(rf'^{dep} = "([^"]+)"',rf'{dep} = {{ version="\1", default-features=false }}',text,flags=re.M)
        if name!='LibJS':text=re.sub(r'crate-type = .*', 'crate-type = ["rlib"]',text)
        if name=='LibJS':text=text.replace('[dependencies]','[dependencies]\nlibregex_rust={path="../../LibRegex/Rust",default-features=false}')
        manifest.write_text(text)
        for f in (crate/'src').rglob('*.rs'):
            text=f.read_text();at=injection_offset(text);prefix='#[allow(unused_imports)]\nuse std::prelude::*;\n'
            if f.name=='lib.rs' and f.parent==crate/'src':
                prefix='#[macro_use]\nextern crate alloc;\n#[macro_use]\nextern crate std;\n'+prefix
            text=text[:at]+prefix+text[at:]
            if f==crate/'src/lib.rs':text='#![no_std]\n'+text
            f.write_text(text)
    # The upstream global allocator imports only the memory API from std.
    alloc=port/'Libraries/RustAllocator.rs';text=alloc.read_text().replace('std::alloc::','alloc::alloc::');at=injection_offset(text);text=text[:at]+'extern crate alloc;\n'+text[at:];alloc.write_text(text)
    root=port/'Libraries/LibJS/Rust/src/lib.rs'
    root.write_text(root.read_text().replace('extern crate std;','extern crate std;\nextern crate libregex_rust;'))
    root.write_text(root.read_text()+'''\n#[panic_handler]
fn native_panic(info:&core::panic::PanicInfo<'_>)->! {
    std::log(format_args!("LADYBIRD_VM|FAIL|RUST_PANIC|{info}\\n"));std::process::abort()
}
''')
    # hashbrown's destructor conservatively keeps the name borrows alive.
    # End that temporary validation set before moving the owned names out.
    parser=port/'Libraries/LibRegex/Rust/src/parser.rs';text=parser.read_text();old='Self::validate_backrefs(&disjunction, &group_names)?;';assert text.count(old)==1;parser.write_text(text.replace(old,old+'\n        drop(group_names);'))
    parser=port/'Libraries/LibJS/Rust/src/parser/declarations.rs';text=parser.read_text();old='        ParsedParameters {\n            parameters,\n            function_length,\n            parameter_info,';assert text.count(old)==1;parser.write_text(text.replace(old,'        drop(seen_parameter_names);\n'+old))
    target=json.loads((ROOT/'rust/targets/aarch64-sel4-microkit.json').read_text());target['has-thread-local']=False;target.pop('link-script',None)
    (stage/'aarch64-nexatrode.json').write_text(json.dumps(target,indent=2)+'\n')
    (stage/'preparation.json').write_text(json.dumps(dict(upstream_commit=PIN,upstream_archive_sha256=archive_sha,saved_data_used=False,scope='Memory-only no_std parser/runtime experiment; no complete Rust std or POSIX layer',original={str(f.relative_to(src)):hashlib.sha256(f.read_bytes()).hexdigest() for f in src.rglob('*') if f.is_file()},port={str(f.relative_to(port)):hashlib.sha256(f.read_bytes()).hexdigest() for f in port.rglob('*') if f.is_file()}),indent=2)+'\n')
    print(stage)
if __name__=='__main__':main()
