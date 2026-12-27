#!/usr/bin/env python3
"""Fingerprint and compose the diskless native Page fixture."""
import importlib.util,json,os,shutil,subprocess
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha,verify_base_inputs
def files(d):return {str(p.relative_to(d)):sha(p) for p in d.rglob('*') if p.is_file() and p.name!='.DS_Store' and '__pycache__' not in p.parts}
def main():
    base=ROOT/'build/ladybird-native-dom';m=json.loads((base/'build.json').read_text());profile=json.loads((STAGE/'profile.json').read_text())
    assert profile['base_manifest_sha256']==sha(base/'build.json')
    # The test harness gains only two named negative cases. All prerequisites'
    # recorded source files and artifacts remain unchanged.
    verify_base_inputs(m)
    sdk=next(Path(p).parent.parent for p in m['inputs'] if p.endswith('/bin/microkit'))
    spec=importlib.util.spec_from_file_location('web_contract',ROOT/'experiments/ladybird-native-web/contract.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
    c.validate(c.SYSTEM);(STAGE/'probe.system').write_text(c.SYSTEM)
    headers=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-readelf','--program-headers',str(STAGE/'libweb_probe.elf')],text=True)
    tls=next(l.split() for l in headers.splitlines() if l.strip().startswith('TLS'));assert int(tls[-1],16)<=16 and int(tls[5],16)<=65520
    with (STAGE/'compose.log').open('w') as out:subprocess.run([str(sdk/'bin/microkit'),str(STAGE/'probe.system'),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/'loader.img'),'-r',str(STAGE/'report.txt')],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=out,stderr=subprocess.STDOUT,check=True)
    licenses=STAGE/'licenses';shutil.copytree(base/'licenses',licenses,dirs_exist_ok=True)
    names=['LibWeb/Page/Page.cpp','LibWeb/Platform/Timer.cpp','LibWeb/Platform/EventLoopPlugin.cpp',
        'LibGfx/Bitmap.cpp','LibGfx/ShareableBitmap.cpp','LibIPC/File.cpp','LibCore/AnonymousBuffer.cpp','LibCore/System.cpp','LibWeb/Loader/FileRequest.cpp']
    copyrights=sorted({line.strip(' /*\t') for name in names for line in (STAGE/'source/Libraries'/name).read_text().split('#include',1)[0].splitlines() if 'copyright' in line.lower()})
    (licenses/'LibWeb-native-page-copyrights.txt').write_text('\n'.join(copyrights)+'\n')
    inputs=dict(m['inputs']);inputs[str(base/'build.json')]=sha(base/'build.json')
    for key in ('source','generated','support','profile','runtime-objects'):
        inputs.update({str(STAGE/key/p):h for p,h in files(STAGE/key).items()})
    for p in ('profile.json','preparation.json','link-command.json'):inputs[str(STAGE/p)]=sha(STAGE/p)
    for arg in json.loads((STAGE/'link-command.json').read_text()):
        p=Path(arg)
        if p.is_absolute() and p.is_file() and p.suffix in ('.o','.a','.ld'):inputs[str(p)]=sha(p)
    sources=dict(m['port_sources']);sources.update({str(HERE/n):h for n,h in files(HERE).items()})
    for name in ('ladybird_page_utm.py','ladybird_web_utm.py','ladybird_page_contract_test.py'):
        p=ROOT/'tests'/name;sources[str(p)]=sha(p)
    # Always fingerprint the current shared harness rather than the earlier
    # fixture's version; that file is verified again by the runner before boot.
    inputs[str(ROOT/'tests/ladybird_web_utm.py')]=sha(ROOT/'tests/ladybird_web_utm.py')
    result=dict(upstream_commit=m['upstream_commit'],scope='Native upstream Page and platform timers/event-loop plugin; not yet a runnable upstream Document',
        upstream_document_backend=False,saved_data_used=False,storage=False,network=False,
        denial_test=profile['denial_test'],denial_kind=profile['denial_kind'],port_sources=sources,ported_files={},inputs=inputs,
        artifacts={p:sha(STAGE/p) for p in ('libweb_probe.elf','loader.img','probe.system')},licenses=files(licenses))
    (STAGE/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS composed isolated headless Page fixture')
if __name__=='__main__':main()
