// SPDX-License-Identifier: BSD-2-Clause
#include "flex_limits.h"
#include <cassert>
int main(){
 for(unsigned i=0;i<=8;++i)assert(NativeFlex::admit(i));
 for(unsigned i=9;i<1000;++i)assert(!NativeFlex::admit(i));
 assert(!NativeFlex::admit(~0u));
}
