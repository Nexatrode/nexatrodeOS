// SPDX-License-Identifier: BSD-2-Clause
#include "page_limits.h"
#include <cassert>
int main(){
 assert(PageLimits::admit(1,0,0,0,0,0));
 assert(PageLimits::admit(100,5000,10,4,0,5));
 assert(!PageLimits::admit(500,0,2,0,0,0));
 assert(!PageLimits::admit(1,65537,0,0,0,0));
 assert(!PageLimits::admit(1,0,49,0,0,0));
 assert(!PageLimits::admit(1,0,0,49,0,0));
 for(unsigned kind=1;kind<=3;++kind)assert(!PageLimits::admit(1,0,0,0,kind,0));
 assert(!PageLimits::admit(1,0,0,0,0,65));
}
