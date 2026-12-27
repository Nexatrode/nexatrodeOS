#!/usr/bin/env python3
"""Compose a diskless, networkless, fingerprinted Document fixture."""
import importlib.util,json,os,shutil,subprocess
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha

def files(directory):return {str(p.relative_to(directory)):sha(p) for p in directory.rglob('*') if p.is_file() and p.name!='.DS_Store' and '__pycache__' not in p.parts and '/target/' not in str(p)}
def main():
    base=ROOT/'build/ladybird-native-html-dom';m=json.loads((base/'build.json').read_text())
    for key in ('inputs','port_sources'):
        for name,h in m[key].items():assert sha(Path(name))==h,name
    sdk=next(Path(p).parent.parent for p in m['inputs'] if p.endswith('/bin/microkit'))
    spec=importlib.util.spec_from_file_location('native_contract',ROOT/'experiments/ladybird-native-web/contract.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);c.validate(c.SYSTEM)
    (STAGE/'probe.system').write_text(c.SYSTEM)
    with (STAGE/'compose.log').open('w') as out:subprocess.run([str(sdk/'bin/microkit'),str(STAGE/'probe.system'),'--board','qemu_virt_aarch64_el1','--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/'loader.img'),'-r',str(STAGE/'report.txt')],env=dict(os.environ,MICROKIT_SDK=str(sdk)),stdout=out,stderr=subprocess.STDOUT,check=True)
    inputs=dict(m['inputs']);inputs[str(base/'build.json')]=sha(base/'build.json')
    for key in ('source','generated','support','profile','assets'):
        inputs.update({str(STAGE/key/n):h for n,h in files(STAGE/key).items()})
    for arg in json.loads((STAGE/'link-command.json').read_text()):
        p=Path(arg)
        if p.is_absolute() and p.is_file() and p.suffix in ('.o','.a','.ld'):inputs[str(p)]=sha(p)
    sources=dict(m['port_sources']);sources.update({str(HERE/n):h for n,h in files(HERE).items()})
    sources[str(ROOT/'tests/utm_vault_key_storage.py')]=sha(ROOT/'tests/utm_vault_key_storage.py')
    licenses=STAGE/'licenses';shutil.copytree(base/'licenses',licenses,dirs_exist_ok=True)
    shutil.copyfile(STAGE/'assets/Roboto-OFL.txt',licenses/'Roboto-OFL.txt')
    copyright_lines=set()
    for name in json.loads((HERE/'sources.json').read_text()):
        if not name.startswith('Lib'):continue
        text=(STAGE/'source/Libraries'/name).read_text().split('#include',1)[0]
        copyright_lines.update(line.strip(' /*\t') for line in text.splitlines() if 'copyright' in line.lower())

    for directory in ('source/Libraries/LibWeb/CSS','profile'):
        for p in (STAGE/directory).glob('*.cpp'):
            copyright_lines.update(line.strip(' /*\t') for line in p.read_text().split('#include',1)[0].splitlines() if 'copyright' in line.lower())
    (licenses/'LibWeb-native-css-copyrights.txt').write_text('\n'.join(sorted(copyright_lines))+'\n')
    for dep in ('ttf-parser-0.25.1','core_maths-0.1.1','libm-0.2.16'):
        matches=list((Path.home()/'.cargo/registry/src').glob('*/'+dep));assert len(matches)==1,dep
        for license in matches[0].glob('LICENSE*'):shutil.copyfile(license,licenses/(dep+'-'+license.name))
    profile=json.loads((STAGE/'profile.json').read_text())
    result=dict(upstream_commit=m['upstream_commit'],scope='Native headless CSS parsing, selectors, cascade and computed styles on real DOM nodes',upstream_document_backend=True,saved_data_used=False,pixel_wifi_touched=False,network=False,storage=False,denial_test=profile['denial_test'],denial_kind=profile['denial_kind'],port_sources=sources,ported_files={},inputs=inputs,artifacts={p:sha(STAGE/p) for p in ('libweb_probe.elf','loader.img','probe.system')},licenses=files(licenses))
    (STAGE/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS composed diskless native Document fixture')
if __name__=='__main__':main()
