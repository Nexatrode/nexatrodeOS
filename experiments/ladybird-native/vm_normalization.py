#!/usr/bin/env python3
"""Embed Unicode 17's normalization test matrix for the native ICU backend."""
import hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    stage=HERE.parents[1]/'build/ladybird-native-vm'
    src=Path.home()/'github/ladybird/Build/vcpkg/buildtrees/icu/src/icu4c-78-d126083f3e.clean/source/data/unidata/NormalizationTest.txt'
    dest=stage/'dependencies/unicode/NormalizationTest.txt'
    expected=json.loads((HERE/'icu_inputs.json').read_text())['normalization_tests_sha256']
    if src.is_file():shutil.copyfile(src,dest)
    assert hashlib.sha256(dest.read_bytes()).hexdigest()==expected
    text=dest.read_text();assert text.startswith('# NormalizationTest-17.0.0.txt')
    units=[];rows=[];maximum=0
    for line in text.splitlines():
        line=line.split('#')[0].strip()
        if not line or line.startswith('@'):continue
        cols=line.split(';')[:5];assert len(cols)==5;row=[]
        for col in cols:
            value=''.join(chr(int(c,16)) for c in col.split()).encode('utf-16-le')
            data=[int.from_bytes(value[i:i+2],'little') for i in range(0,len(value),2)]
            row.append((len(units),len(data)));units+=data;maximum=max(maximum,len(data))
        rows.append(row)
    assert maximum<512
    out=['#include <unicode/unorm2.h>','#include <unicode/uchar.h>','#include <stdio.h>','#include <stdlib.h>',
         'static constexpr UChar data[]={'+','.join(map(str,units))+'};',
         'struct Span {unsigned offset,length;};static constexpr Span rows[][5]={']
    out += ['{'+','.join('{'+str(o)+','+str(n)+'}' for o,n in row)+'},' for row in rows]
    out+=['};',r'''
extern "C" unsigned native_unicode_normalization_tests(){
 UErrorCode status=U_ZERO_ERROR;
 const UNormalizer2* forms[]={unorm2_getNFCInstance(&status),unorm2_getNFDInstance(&status),unorm2_getNFKCInstance(&status),unorm2_getNFKDInstance(&status)};
 if(U_FAILURE(status))abort();
 UChar output[512];unsigned row_number=0;
 for(auto const& row:rows){
  for(unsigned form=0;form<4;++form)for(unsigned col=0;col<5;++col){
   unsigned expected=form==0?(col<3?1:3):form==1?(col<3?2:4):form==2?3:4;
   status=U_ZERO_ERROR;auto length=unorm2_normalize(forms[form],data+row[col].offset,row[col].length,output,512,&status);
   bool equal=U_SUCCESS(status)&&length==int(row[expected].length);
   for(int i=0;equal&&i<length;++i)equal=output[i]==data[row[expected].offset+i];
   if(!equal){printf("LADYBIRD_VM|FAIL|normalization|row=%u|form=%u|col=%u|status=%d\n",row_number,form,col,status);abort();}
  }
  ++row_number;
 }
 return row_number;
}
extern "C" unsigned long long native_unicode_property_signature(){
 unsigned long long hash=14695981039346656037ull;
 for(unsigned cp=0;cp<0x110000;++cp){
  unsigned values[]={unsigned(u_tolower(cp)),unsigned(u_toupper(cp)),unsigned(u_foldCase(cp,U_FOLD_CASE_DEFAULT)),unsigned(u_charType(cp)),unsigned(u_isIDStart(cp)),unsigned(u_isIDPart(cp))};
  for(auto v:values)for(unsigned shift=0;shift<32;shift+=8){hash^=(v>>shift)&255;hash*=1099511628211ull;}
 }
 return hash;
}
''']
    (stage/'unicode-normalization-tests.cpp').write_text('\n'.join(out)+'\n')
    (stage/'normalization-tests.json').write_text(json.dumps(dict(unicode_version='17.0.0',source_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),rows=len(rows),relations=len(rows)*20,max_utf16_units=maximum,property_code_points=0x110000),indent=2)+'\n')
    print('Embedded',len(rows),'normalization rows,',len(rows)*20,'relations')
if __name__=='__main__':main()
