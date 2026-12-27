// SPDX-License-Identifier: BSD-2-Clause
#include "policy.h"
#include <cassert>
int main(){
 for(auto s:{"https://example.com/","https://www.iana.org/help/example-domains","https://www.w3.org/History/19921103-hypertext/hypertext/WWW/TheProject.html"})assert(HTTPSPolicy::allowed(s,18443,18444,18445));
 for(auto s:{"https://example.net/","https://docs.example.org/page?q=1","https://example.com:443/","https://10.0.2.2:443/"})assert(HTTPSPolicy::allowed(s,18443,18444,18445));
 for(auto s:{"https://www.iana.org@evil/","http://example.com/","https://example.com:444/","https://bad..example/","https://-bad.example/","https://bad-.example/","https://[::1]/"})assert(!HTTPSPolicy::allowed(s,18443,18444,18445));
 for(unsigned n=300;n<400;++n)assert(HTTPSPolicy::redirect(n)==(n==301||n==302||n==303||n==307||n==308));
 using HTTPSPolicy::redirect_allowed;
 assert(redirect_allowed(true,false,true,1));
 assert(!redirect_allowed(false,false,true,1));
 assert(redirect_allowed(false,true,true,4));
 assert(!redirect_allowed(true,false,true,5));
 assert(!redirect_allowed(true,false,false,1));
 using HTTPSPolicy::redirect_to_get;
 assert(redirect_to_get(301,"POST"));assert(redirect_to_get(302,"POST"));assert(redirect_to_get(303,"POST"));
 assert(redirect_to_get(303,"PATCH"));assert(redirect_to_get(303,"DELETE"));
 for(auto method:{"GET","HEAD","PATCH","DELETE"})assert(!redirect_to_get(301,method));
 for(auto method:{"GET","HEAD","PATCH","DELETE"})assert(!redirect_to_get(302,method));
 for(auto method:{"GET","HEAD"})assert(!redirect_to_get(303,method));
 for(auto status:{307u,308u})for(auto method:{"GET","HEAD","POST","PATCH","DELETE"})assert(!redirect_to_get(status,method));
 assert(HTTPSPolicy::allowed("https://10.0.2.2:18443/index.html",18443,18444,18445));
 assert(HTTPSPolicy::allowed("https://10.0.2.2:18445/cors",18443,18444,18445));
 assert(HTTPSPolicy::same_origin("https://example.com/a","https://example.com/b"));
 assert(!HTTPSPolicy::same_origin("https://example.com/a","https://www.iana.org/b"));
 using namespace HTTPSPolicy;
 assert(allowed("https://10.0.2.2:18443/",18443,18444,18445));
 for(auto u:{"http://10.0.2.2:18443/","https://example.com:18443/","https://10.0.2.2:18443.evil/","https://user@10.0.2.2:18443/","https://10.0.2.2:18446/","https://10.0.2.2:18443\\evil/"})assert(!allowed(u,18443,18444,18445));
 assert(same_origin("https://10.0.2.2:18443/a","https://10.0.2.2:18443/b"));
 assert(!same_origin("https://10.0.2.2:18443/a","https://10.0.2.2:18444/b"));
 assert(metadata(1,7,7,0,200,100,65536,65536));
 assert(!metadata(1,7,8,0,200,100,1,65536));
 assert(!metadata(1,7,7,0,200,16385,1,65536));
 assert(!metadata(1,7,7,0,200,100,65537,65536));
 assert(!metadata(2,7,7,9,0,100,0,65536));
}
