/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <stddef.h>
namespace NativeEditing {
template<class View> size_t shaped_prefix_units(View const& view){
 auto length=view.length_in_code_units();size_t count=length<4096?length:4096;
 if(count && count<length){auto before=view.code_unit_at(count-1),after=view.code_unit_at(count);
  if(before>=0xd800 && before<=0xdbff && after>=0xdc00 && after<=0xdfff)--count;
 }
 return count;
}
}
