// SPDX-License-Identifier: BSD-2-Clause
#include "page_limits.h"
#include "css_limits.h"
#include <cassert>
int main(){
 assert(PageLimits::admit_text(0,0));
 assert(PageLimits::admit_text(256*1024,PageLimits::text_node_code_units));
 assert(!PageLimits::admit_text(0,PageLimits::text_node_code_units+1));
 assert(PageLimits::admit_text(PageLimits::text_bytes-1,1));
 assert(!PageLimits::admit_text(PageLimits::text_bytes,1));
 assert(!PageLimits::admit_text(PageLimits::text_bytes+1,0));
 static_assert(PageLimits::admits_attribute_value(163523,22451));
 static_assert(!PageLimits::admits_attribute_value(0,32 * 1024 + 1));
 static_assert(!PageLimits::admits_attribute_value(PageLimits::bytes,1));
 static_assert(PageLimits::admits_inline_script_text(0, 0, 21239));
 static_assert(PageLimits::admits_inline_script_text(16 * 1024, 16 * 1024, 48 * 1024));
 static_assert(!PageLimits::admits_inline_script_text(16 * 1024, 16 * 1024, 48 * 1024 + 1));
 static_assert(PageLimits::admits_inline_script_text(0, 64 * 1024, 64 * 1024));
 static_assert(!PageLimits::admits_inline_script_text(0, 128 * 1024, 1));
 static_assert(!PageLimits::admits_inline_script_text(0, 128 * 1024 + 1, 0));
 static_assert(NativeCSSLimits::admits_inline_stylesheet_text(0,8276));
 static_assert(NativeCSSLimits::admits_inline_stylesheet_text(4*8276,8276));
 static_assert(NativeCSSLimits::admits_inline_stylesheet_text(32768,32768));
 static_assert(NativeCSSLimits::admits_inline_stylesheet_text(39476,124047));
 static_assert(NativeCSSLimits::admits_inline_stylesheet_text(64 * 1024,128 * 1024));
 static_assert(!NativeCSSLimits::admits_inline_stylesheet_text(64 * 1024,128 * 1024 + 1));
 static_assert(!NativeCSSLimits::admits_inline_stylesheet_text(192 * 1024 + 1,0));
 assert(PageLimits::intersects_vertical_viewport(80,16,0,100,false));
 assert(!PageLimits::intersects_vertical_viewport(120,16,0,100,false));
 assert(PageLimits::intersects_vertical_viewport(120,16,100,100,false));
 assert(!PageLimits::intersects_vertical_viewport(120,16,100,100,true));
 assert(PageLimits::intersects_vertical_viewport(80,16,500,100,true));
 assert(PageLimits::admit(1,0,0,0,0,0));
 assert(PageLimits::admit(100,5000,10,4,0,5));
 assert(PageLimits::admit(1000,0,12,4,0,0));
 auto reserve=8*(2+3+8);
 assert(PageLimits::admit(PageLimits::nodes-reserve,0,2,3,0,0));
 assert(!PageLimits::admit(PageLimits::nodes-reserve+1,0,2,3,0,0));
 assert(!PageLimits::admit(PageLimits::nodes+1,0,0,0,0,0));
 assert(PageLimits::admit(1,512*1024,0,0,0,0));
 assert(!PageLimits::admit(1,512*1024+1,0,0,0,0));
 assert(!PageLimits::admit(1,0,49,0,0,0));
 assert(!PageLimits::admit(1,0,0,49,0,0));
 for(unsigned kind=1;kind<=3;++kind)assert(!PageLimits::admit(1,0,0,0,kind,0));
 assert(!PageLimits::admit(1,0,0,0,0,65));
}
