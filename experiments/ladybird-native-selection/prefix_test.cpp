// SPDX-License-Identifier: BSD-2-Clause
#include "selection_prefix.h"
#include <cassert>
#include <cstdint>
#include <vector>
struct View {
 std::vector<uint16_t> data;
 size_t length_in_code_units()const{return data.size();}
 uint16_t code_unit_at(size_t n)const{return data.at(n);}
};
int main(){
 View v{};assert(NativeEditing::shaped_prefix_units(v)==0);
 v.data.assign(4097,0x41);assert(NativeEditing::shaped_prefix_units(v)==4096);
 v.data[4095]=0xd83d;v.data[4096]=0xde00;assert(NativeEditing::shaped_prefix_units(v)==4095);
 v.data[4096]=0x42;assert(NativeEditing::shaped_prefix_units(v)==4096); // isolated surrogate is replaced by shaper
 v.data.assign(4097,0x41);v.data[4094]=0xd83d;v.data[4095]=0xde00;assert(NativeEditing::shaped_prefix_units(v)==4096);
 v.data={0xd83d,0xde00};assert(NativeEditing::shaped_prefix_units(v)==2);
 v.data={0xd800};assert(NativeEditing::shaped_prefix_units(v)==1);
}
