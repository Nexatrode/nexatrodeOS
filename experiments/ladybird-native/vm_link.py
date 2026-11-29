#!/usr/bin/env python3
"""Link diagnostics for the isolated VM; unresolved imports are fatal."""
import json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];LLVM=Path('/opt/homebrew/opt/llvm/bin')

def main():
    s=ROOT/'build/ladybird-native-vm';base=ROOT/'build/ladybird-native';m=json.loads((base/'build.json').read_text())
    sdk=next(Path(p).parents[3] for p in m['runtime_inputs'] if p.endswith('/lib/libmicrokit.a'))
    board=next(Path(p).parent for p in m['runtime_inputs'] if p.endswith('/lib/libmicrokit.a'))
    cpp=json.loads((s/'cpp-status.json').read_text());support=json.loads((s/'support-status.json').read_text())
    assert cpp['all'] and not cpp['failed'] and not support['failed']
    objects=list(map(Path,cpp['objects']+support['objects']))
    assert len(objects)==len(set(objects)), 'duplicate native translation unit'
    # UTF conversion implementation is already cross-compiled in the GC build.
    objects += list((base/'obj').glob('*-simdutf.o'))
    objects += [s/'vm_runtime.c.o',s/'vm_entry.S.o',s/'unsupported.S.o',base/'obj/registers.S.o']
    unsupported=json.loads((ROOT/'experiments/ladybird-native/vm_unsupported.json').read_text())['functions']
    unicode_objects=[p for p in objects if p.name.startswith('Libraries_LibUnicode_')]
    defined=set()
    for p in unicode_objects:
        for line in subprocess.check_output([str(LLVM/'llvm-nm'),'--defined-only','--extern-only',str(p)],text=True).splitlines():
            parts=line.split()
            if len(parts)>=3 and parts[-2] in ('T','W'):defined.add(parts[-1])
    implemented=[row for row in unsupported if row['symbol'] in defined]
    unsupported=[row for row in unsupported if row['symbol'] not in defined]
    (s/'unicode-bindings.json').write_text(json.dumps(dict(implemented=implemented,remaining_denials=unsupported),indent=2)+'\n')
    asm=['.text']
    for i,row in enumerate(unsupported):
        symbol=row['symbol'];description=row['description'];assert all(c.isalnum() or c=='_' for c in symbol)
        assert description.startswith('Unicode::') or symbol.startswith('unicode_') or description.startswith(('AK::String::equals_ignoring_case(', 'AK::String::to_lowercase(', 'AK::String::to_uppercase('))
        assert not symbol.startswith('_Z') or '(' in description, 'data bindings cannot be replaced'
        assert subprocess.check_output([str(LLVM/'llvm-cxxfilt'),symbol],text=True).strip()==description
        asm += [f'.global {symbol}',f'.type {symbol}, %function',f'{symbol}:',f'adrp x0, .Lunsupported_{i}',f'add x0, x0, :lo12:.Lunsupported_{i}','b native_vm_unsupported']
    asm+=['.section .rodata']
    for i,row in enumerate(unsupported):asm += [f'.Lunsupported_{i}:', '.asciz '+json.dumps(row['description'])]
    (s/'unsupported.S').write_text('\n'.join(asm)+'\n')
    libc=ROOT/'build/netsurf-native/sysroot/lib'
    linker=(board/'microkit.ld').read_text().replace('    data PT_LOAD;','    data PT_LOAD;\n    tls PT_TLS FLAGS(4);').replace('ENTRY(_start);','ENTRY(native_vm_start);')
    tls='''    .tdata : ALIGN(16) { __nexa_tls_start = .; *(.tdata .tdata.*) __nexa_tls_file_end = .; } :data :tls
    .tbss (NOLOAD) : ALIGN(16) { *(.tbss .tbss.*) __nexa_tls_end = .; } :data :tls
'''
    linker=linker.replace('    .bss :',tls+'\n    .bss :');(s/'native-vm.ld').write_text(linker)
    for name in ('vm_runtime.c','vm_entry.S'):
        subprocess.run([str(LLVM/'clang'),'--target=aarch64-none-elf','-mcpu=cortex-a53','-O2','-D_GNU_SOURCE','-ffreestanding','-fno-stack-protector','-I',str(ROOT/'experiments/ladybird-native/vm-include'),'-I',str(base/'overlay'),'-I',str(ROOT/'build/netsurf-native/sysroot/include'),'-I',str(board.parent/'include'),'-c',str(ROOT/'experiments/ladybird-native'/name),'-o',str(s/(name+'.o'))],check=True)
    subprocess.run([str(LLVM/'clang'),'--target=aarch64-none-elf','-c',str(s/'unsupported.S'),'-o',str(s/'unsupported.S.o')],check=True)
    linker=shutil.which('ld.lld');assert linker,'LLVM ELF linker required'
    command=[linker,'--gc-sections','--no-demangle','--error-limit=0','-L',str(board),'-T',str(s/'native-vm.ld'),'-o',str(s/'libjs_vm.elf'),*map(str,objects),str(s/'icu-data.o'),'--start-group',str(s/'rust-target/aarch64-nexatrode/release/liblibjs_rust.a'),str(s/'libtommath-native.a'),str(s/'simdjson-native.o'),str(s/'libicuuc-native.a'),'-lmicrokit',str(libc/'libc.a'),str(libc/'libm.a'),'--end-group']
    (s/'link-command.json').write_text(json.dumps(command,indent=2)+'\n')
    with (s/'vm-link.log').open('w') as f:
        r=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:print((s/'vm-link.log').read_text()[-4500:]);raise SystemExit(1)
    print('PASS native VM ELF linked')
if __name__=='__main__':main()
