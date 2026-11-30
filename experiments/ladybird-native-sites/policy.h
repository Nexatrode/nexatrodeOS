// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
#include <initializer_list>
namespace HTTPSPolicy {
inline size_t authority_end(char const* s){size_t n=0;char const scheme[]="https://";for(;scheme[n];++n)if(s[n]!=scheme[n])return 0;for(;s[n]&&s[n]!='/';++n)if((unsigned char)s[n]<=32||s[n]=='\\'||s[n]=='@'||s[n]=='#'||s[n]=='?')return 0;return n;}
inline bool same_origin(char const* a,char const* b){auto n=authority_end(a);if(!n||authority_end(b)!=n)return false;for(size_t i=0;i<n;++i)if(a[i]!=b[i])return false;return true;}
inline bool allowed(char const* s,unsigned good,unsigned bad){
 for(size_t n=0;s[n];++n)if(n>=2047||(unsigned char)s[n]<=32||(unsigned char)s[n]>=127||s[n]=='\\')return false;
 auto end=authority_end(s);if(!end||s[end]!='/')return false;
 for(auto host:{"https://example.com","https://www.iana.org","https://www.w3.org"}){
  size_t n=0;while(host[n]&&s[n]==host[n])++n;
  if(!host[n]&&n==end)return true;
 }
 char const prefix[]="https://10.0.2.2:";size_t i=0;for(;prefix[i];++i)if(s[i]!=prefix[i])return false;
 unsigned port=0,digits=0;for(;s[i]>='0'&&s[i]<='9';++i){if(++digits>5)return false;port=port*10+s[i]-'0';}
 return s[i]=='/'&&digits&&(port==good||port==bad);
}
inline bool redirect(unsigned status){return status==301||status==302||status==303||status==307||status==308;}
inline bool metadata(unsigned state,unsigned seq,unsigned expected,unsigned error,unsigned status,unsigned headers,unsigned body,unsigned cap){return state==1&&seq==expected&&!error&&status>=100&&status<=599&&headers<=16384&&body<=cap;}
}
