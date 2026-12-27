#!/usr/bin/env python3
"""Generate exact Unicode 17 identifier properties from ICU's public UCD data."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    s=ROOT/'build/ladybird-native-vm'
    source=Path.home()/'github/ladybird/Build/vcpkg/buildtrees/icu/src/icu4c-78-d126083f3e.clean'
    dest=s/'dependencies/unicode';dest.mkdir(parents=True,exist_ok=True)
    if (source/'source/data/unidata/DerivedCoreProperties.txt').is_file():
        for name,p in [('DerivedCoreProperties.txt',source/'source/data/unidata/DerivedCoreProperties.txt'),('UnicodeData.txt',source/'source/data/unidata/UnicodeData.txt'),('LICENSE',source/'LICENSE')]:
            shutil.copyfile(p,dest/name)
    else:
        # The immutable ICU source and UCD inputs were already captured and
        # hashed by the first VM checkpoint. Reuse that cache when the local
        # Ladybird build checkout has been removed, but reject any drift.
        old=json.loads((dest/'sources.json').read_text())
        for name in ('DerivedCoreProperties.txt','UnicodeData.txt','LICENSE'):
            assert hashlib.sha256((dest/name).read_bytes()).hexdigest()==old[name],name
        assert (dest/'DerivedCoreProperties.txt').read_text().startswith('# DerivedCoreProperties-17.0.0.txt')
    text=(dest/'DerivedCoreProperties.txt').read_text();assert text.startswith('# DerivedCoreProperties-17.0.0.txt')
    tables={n:[] for n in ('ID_Start','ID_Continue')}
    for line in text.splitlines():
        fields=line.split('#')[0].strip().split(';')
        if len(fields)!=2 or fields[1].strip() not in tables:continue
        a=fields[0].strip().split('..');lo=int(a[0],16);hi=int(a[-1],16);t=tables[fields[1].strip()]
        assert not t or lo>t[-1][1]
        t.append((lo,hi))
    cpp=['// Unicode 17 data: Unicode License v3; see dependencies/unicode/LICENSE.', '#include <stdint.h>', 'struct Range {uint32_t lo,hi;};',
         'template<unsigned N> static bool contains(Range const(&r)[N],uint32_t cp){unsigned lo=0,hi=N;while(lo<hi){unsigned m=lo+(hi-lo)/2;if(cp<r[m].lo)hi=m;else if(cp>r[m].hi)lo=m+1;else return true;}return false;}']
    for name,ranges in tables.items():
        fn='start' if name=='ID_Start' else 'continue'
        cpp+=['static constexpr Range '+name+'[]={'+','.join('{'+hex(a)+','+hex(b)+'}' for a,b in ranges)+'};',f'extern "C" bool unicode_code_point_has_identifier_{fn}_property(uint32_t cp){{return contains({name},cp);}}']
    separators=[int(line.split(';')[0],16) for line in (dest/'UnicodeData.txt').read_text().splitlines() if line.split(';')[2]=='Zs']
    cpp+=['extern "C" bool unicode_code_point_has_space_separator_general_category(uint32_t cp){switch(cp){'+''.join(f'case {hex(cp)}:' for cp in separators)+'return true;default:return false;}}']
    (s/'unicode-identifiers.cpp').write_text('\n'.join(cpp)+'\n')
    (dest/'sources.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.name!='sources.json'},indent=2)+'\n')
    print('Generated complete Unicode 17 ID_Start and ID_Continue tables')
if __name__=='__main__':main()
