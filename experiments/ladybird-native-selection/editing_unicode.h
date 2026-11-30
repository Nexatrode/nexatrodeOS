/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Optional.h>
#include <AK/Types.h>
#include <AK/Utf16View.h>
#include <AK/Vector.h>
extern "C" i32 native_edit_boundaries_utf16(u16 const*,size_t,u32*,size_t);
namespace NativeEditing {
inline Optional<Vector<u32>> boundaries(Utf16View const& value){
 size_t length=value.length_in_code_units();if(length>65536)return {};
 Vector<u16> input;input.ensure_capacity(length?length:1);
 for(size_t i=0;i<length;++i)input.append(value.code_unit_at(i));
 if(input.is_empty())input.append(0); // Nonnull storage, including the empty logical value.
 Vector<u32> result;result.resize(length+1);
 auto count=native_edit_boundaries_utf16(input.data(),length,result.data(),result.size());
 if(count<=0 || size_t(count)>result.size())return {};
 result.resize(size_t(count));
 if(result.first()!=0 || result.last()!=length)return {};
 for(size_t i=1;i<result.size();++i)if(result[i]<=result[i-1] || result[i]>length)return {};
 return move(result);
}
}
