// SPDX-License-Identifier: BSD-2-Clause
#include <cassert>
#include <cstring>
#include "policy.h"
int main(){
 using namespace HTTPSPolicy;
 assert(allowed("https://10.0.2.2:18443/",18443,18444));
 for(auto u:{"http://10.0.2.2:18443/","https://example.com:18443/","https://10.0.2.2:18443.evil/","https://user@10.0.2.2:18443/","https://10.0.2.2:18445/","https://10.0.2.2:18443\\evil/"})assert(!allowed(u,18443,18444));
 assert(same_origin("https://10.0.2.2:18443/a","https://10.0.2.2:18443/b"));
 assert(!same_origin("https://10.0.2.2:18443/a","https://10.0.2.2:18444/b"));
 assert(metadata(1,7,7,0,200,100,65536,65536));
 assert(!metadata(1,7,8,0,200,100,1,65536));
 assert(!metadata(1,7,7,0,200,16385,1,65536));
 assert(!metadata(1,7,7,0,200,100,65537,65536));
 assert(!metadata(2,7,7,9,0,100,0,65536));
}
