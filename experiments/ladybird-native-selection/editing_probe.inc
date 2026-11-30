/* SPDX-License-Identifier: BSD-2-Clause
 * Native test utility, separate from the DOM/keyboard editing implementation.
 */
static void run_editing_unicode_probe(){
 auto empty=NativeEditing::boundaries(Utf16View{});VERIFY(empty.has_value() && empty->size()==1 && (*empty)[0]==0);
 char16_t sample[]={0x65,0x301,13,10,0xd83e,0xddd1,0x200d,0xd83d,0xdd2c,0xd800,0x41};
 auto mixed=NativeEditing::boundaries(Utf16View{sample,sizeof(sample)/sizeof(sample[0])});
 u32 expected[]={0,2,4,9,10,11};VERIFY(mixed.has_value() && mixed->size()==6);
 for(size_t i=0;i<6;++i)VERIFY((*mixed)[i]==expected[i]);
 char16_t pair[]={0xd83d,0xde00};auto scalar=NativeEditing::boundaries(Utf16View{pair,2});VERIFY(scalar.has_value() && scalar->size()==2 && (*scalar)[1]==2);
 char16_t broken[]={0xd800,0xd800,0xdc00,0xdc00};auto repair=NativeEditing::boundaries(Utf16View{broken,4});
 VERIFY(repair.has_value() && repair->size()==4 && (*repair)[0]==0 && (*repair)[1]==1 && (*repair)[2]==3 && (*repair)[3]==4);
 Vector<char16_t> long_value;long_value.resize(4097);for(auto& unit:long_value)unit=0x61;
 auto long_result=NativeEditing::boundaries(Utf16View{long_value.data(),long_value.size()});VERIFY(long_result.has_value() && long_result->size()==4098 && (*long_result)[4097]==4097);
 long_value.resize(65536);for(auto& unit:long_value)unit=0x61;
 auto maximum=NativeEditing::boundaries(Utf16View{long_value.data(),long_value.size()});VERIFY(maximum.has_value() && maximum->size()==65537 && (*maximum)[65536]==65536);
 long_value.append(0x61);VERIFY(!NativeEditing::boundaries(Utf16View{long_value.data(),long_value.size()}).has_value());
 printf("SELECTION|CHECK|native-Unicode-boundaries|cases=7\n");
}
