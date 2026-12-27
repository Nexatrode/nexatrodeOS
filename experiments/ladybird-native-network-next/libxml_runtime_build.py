#!/usr/bin/env python3
"""Build a diskless, standalone libxml test; never uses the regular VM."""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VM = ROOT / 'build/ladybird-native-vm'
STAGE = ROOT / 'build/ladybird-libxml-runtime-probe'
XML = ROOT / 'build/ladybird-libxml-native-probe'
SOURCE = Path('/Volumes/untitled/github/ladybird/Build/vcpkg/buildtrees/libxml2/src/v2.13.8-66cf7e0652.clean')
MBEDTLS = Path('/Volumes/untitled/sel4-personal-os/.cache/mbedtls-3.6.2')


def run(name, command, **kwargs):
    with (STAGE / (name + '.log')).open('w') as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True, **kwargs)


def main():
    assert (XML/'libxml2.a').is_file()
    STAGE.mkdir(parents=True, exist_ok=True)
    old = json.loads((VM/'support-objects/vm_probe.cpp.command.json').read_text())
    flags = [arg for arg in old[1:old.index('-c')] if not arg.startswith('-DNATIVE_VM_TEST_')]
    command = [old[0], '-I', str(XML), '-I', str(SOURCE/'include'), *flags,
               '-c', str(HERE/'libxml_runtime_probe.cpp'), '-o', str(STAGE/'probe.o')]
    if os.getenv('LADYBIRD_XML_WRAPPER_TEST'):
        command.insert(1,'-DLADYBIRD_XML_WRAPPER_TEST=1')
    if os.getenv('LADYBIRD_SRI_TEST'):
        command.insert(1,'-DLADYBIRD_SRI_TEST=1')
    run('compile', command)
    link = json.loads((VM/'link-command.json').read_text())
    link[link.index('-o')+1] = str(STAGE/'libweb_probe.elf')
    old_probe = str(VM/'support-objects/vm_probe.cpp.o')
    assert link.count(old_probe)==1
    link = [str(STAGE/'probe.o') if arg == old_probe else arg for arg in link]
    if os.getenv('LADYBIRD_SRI_TEST'):
        from sri_source import write_patched
        write_patched(STAGE/'SRI.cpp')
        sri=json.loads((ROOT/'build/ladybird-native-fragments/HTMLParser.command.json').read_text())
        sri[1:1]=['-I',str(HERE/'sri-port')]
        sri[sri.index('-c')+1]=str(STAGE/'SRI.cpp')
        sri[sri.index('-o')+1]=str(STAGE/'sri.o')
        if '-MF' in sri: sri[sri.index('-MF')+1]=str(STAGE/'sri.d')
        run('sri-compile',sri)
        link.append(str(STAGE/'sri.o'))
        for name in ('sha256','sha512','platform_util'):
            obj=STAGE/('sri-'+name+'.o')
            run('sri-'+name+'-compile', [str(Path(old[0]).with_name('clang')), '--target=aarch64-none-elf',
                '-O2', '-ffreestanding', '-fno-stack-protector',
                '-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-I',str(MBEDTLS/'include'),
                '-I',str(HERE/'sri-port'),'-DMBEDTLS_CONFIG_FILE="mbedtls_sri_config.h"',
                '-c',str(MBEDTLS/'library'/(name+'.c')),'-o',str(obj)])
            link.append(str(obj))
    if os.getenv('LADYBIRD_XML_WRAPPER_LINK'):
        assert os.getenv('LADYBIRD_XML_WRAPPER_TEST')
        wrapper=json.loads((ROOT/'build/ladybird-native-fragments/HTMLParser.command.json').read_text())
        wrapper[1:1]=['-I',str(XML),'-I',str(SOURCE/'include')]
        wrapper[wrapper.index('-c')+1]=str(ROOT/'build/ladybird-native-sites/source/Libraries/LibXML/Parser/Parser.cpp')
        wrapper[wrapper.index('-o')+1]=str(STAGE/'wrapper.o')
        if '-MF' in wrapper: wrapper[wrapper.index('-MF')+1]=str(STAGE/'wrapper.d')
        run('wrapper-compile',wrapper)
        link.append(str(STAGE/'wrapper.o'))
    link.append(str(XML/'libxml2.a'))
    run('link', link)
    sys.path.insert(0,str(ROOT/'experiments/ladybird-native-web'))
    from contract import SYSTEM, validate
    validate(SYSTEM)
    (STAGE/'probe.system').write_text(SYSTEM)
    manifest=json.loads((VM/'build.json').read_text())
    sdk=next(Path(p).parent.parent for p in manifest['runtime_inputs'] if p.endswith('/bin/microkit'))
    run('compose',[str(sdk/'bin/microkit'),str(STAGE/'probe.system'),'--board','qemu_virt_aarch64_el1',
        '--config','smp-debug','--search-path',str(STAGE),'-o',str(STAGE/'loader.img'),'-r',str(STAGE/'report.txt')],
        env=dict(os.environ,MICROKIT_SDK=str(sdk)))
    print('Built diskless XML fixture')


if __name__ == '__main__':
    main()
