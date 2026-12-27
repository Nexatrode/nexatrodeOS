#!/usr/bin/env python3
"""Compose and fingerprint only the diskless experimental LibWeb fixture."""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
from contract import SYSTEM,validate
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def files(directory):return {str(p.relative_to(directory)):sha(p) for p in sorted(directory.rglob('*')) if p.is_file() and p.name!='.DS_Store' and '__pycache__' not in p.parts}
def main():
    vm=ROOT/'build/ladybird-native-vm';s=ROOT/'build/ladybird-native-web';assert (s/'.disposable-build').is_file()
    base=json.loads((vm/'build.json').read_text());profile=json.loads((s/'profile.json').read_text());assert sha(vm/'build.json')==profile['base_manifest_sha256']
    sdk=next(Path(p).parent.parent for p in base['runtime_inputs'] if p.endswith('/bin/microkit'))
    validate(SYSTEM);(s/'probe.system').write_text(SYSTEM)
    headers=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-readelf','--program-headers',str(s/'libweb_probe.elf')],text=True)
    tls=next(line.split() for line in headers.splitlines() if line.strip().startswith('TLS'));assert int(tls[-1],16)<=16 and int(tls[5],16)<=65520
    with (s/'compose.log').open('w') as out:subprocess.run([str(sdk/'bin/microkit'),str(s/'probe.system'),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(s),'-o',str(s/'loader.img'),'-r',str(s/'report.txt')],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=out,stderr=subprocess.STDOUT,check=True)
    licenses=s/'licenses';shutil.copytree(vm/'licenses',licenses,dirs_exist_ok=True)
    html=s/'port/Libraries/LibWeb/HTML/Parser/Rust'
    copyrights=sorted({line.strip(' /*\t') for p in html.rglob('*.rs') for line in p.read_text()[:6000].splitlines() if 'copyright' in line.lower()})
    (licenses/'LibWeb-HTML-copyrights.txt').write_text('\n'.join(copyrights)+'\n')
    inputs={str(vm/'build.json'):sha(vm/'build.json')}
    for name in ('compile-command.json','link-command.json'):
        tool=Path(json.loads((s/name).read_text())[0]);inputs[str(tool)]=sha(tool)
    inputs.update(base['runtime_inputs'])
    for arg in json.loads((s/'link-command.json').read_text()):
        p=Path(arg)
        if p.is_absolute() and p.is_file() and p.suffix in ('.a','.o','.ld'):inputs[str(p)]=sha(p)
    for name in ('compile-command.json','link-command.json','rust-command.json','preparation.json','profile.json','generated/HTMLTokenizerRustFFI.h','aarch64-nexatrode.json'):inputs[str(s/name)]=sha(s/name)
    m=dict(upstream_commit=base['upstream_commit'],scope='Upstream LibWeb Rust HTML parser -> bounded experimental tree host -> real LibJS mutation; NOT upstream Web::DOM, WebIDL, layout or browser',saved_data_used=False,network=False,storage=False,denial_test=profile['denial_test'],port_sources={str(HERE/n):h for n,h in files(HERE).items()},ported_files=files(s/'port'),inputs=inputs,artifacts={p.name:sha(p) for p in (s/'libweb_probe.elf',s/'loader.img',s/'probe.system')},licenses=files(licenses))
    (s/'build.json').write_text(json.dumps(m,indent=2)+'\n');print('PASS composed diskless LibWeb experimental host')
if __name__=='__main__':main()
