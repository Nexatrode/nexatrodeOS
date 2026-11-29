#!/usr/bin/env python3
"""Build an independent host-ICU reference for the native Unicode regressions."""
import ctypes,hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    s=HERE.parents[1]/'build/ladybird-native-vm';installed=Path.home()/'github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic'
    source=s/'unicode-normalization-tests.cpp';binary=s/'unicode-reference.dylib'
    subprocess.run(['/usr/bin/clang++','-std=c++17','-O2','-dynamiclib','-I',str(s/'dependencies/icu/pristine'),str(source),'-L',str(installed/'lib'),'-licuuc','-Wl,-rpath,'+str(installed/'lib'),'-o',str(binary)],check=True)
    library=ctypes.CDLL(str(binary));library.native_unicode_normalization_tests.restype=ctypes.c_uint
    library.native_unicode_property_signature.restype=ctypes.c_uint64
    icu=ctypes.CDLL(str(installed/'lib/libicuuc.78.dylib'))
    version=(ctypes.c_uint8*4)();unicode_version=(ctypes.c_uint8*4)()
    icu.u_getVersion_78(version);icu.u_getUnicodeVersion_78(unicode_version)
    assert list(unicode_version)==[17,0,0,0]
    rows=library.native_unicode_normalization_tests();signature=library.native_unicode_property_signature()
    expected=json.loads((s/'normalization-tests.json').read_text());assert rows==expected['rows']
    result=dict(icu_version=list(version),unicode_version=list(unicode_version),normalization_rows=rows,normalization_relations=rows*20,property_code_points=0x110000,property_signature=f'{signature:016x}',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),reference_library_sha256=hashlib.sha256((installed/'lib/libicuuc.78.dylib').read_bytes()).hexdigest())
    (s/'unicode-reference.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS host ICU reference',result,flush=True)
if __name__=='__main__':main()
