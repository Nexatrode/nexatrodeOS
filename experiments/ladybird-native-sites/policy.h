// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
#include <initializer_list>
namespace HTTPSPolicy {
inline size_t authority_end(char const* s){size_t n=0;char const scheme[]="https://";for(;scheme[n];++n)if(s[n]!=scheme[n])return 0;for(;s[n]&&s[n]!='/';++n)if((unsigned char)s[n]<=32||s[n]=='\\'||s[n]=='@'||s[n]=='#'||s[n]=='?')return 0;return n;}
inline bool valid_host(char const* host,size_t length){
 if(!length||length>127)return false;
 size_t label=0;
 for(size_t i=0;i<length;++i){
  unsigned char c=host[i];
  if(c=='.'){
   if(!label||host[i-1]=='-')return false;
   label=0;continue;
  }
  if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='-'))return false;
  if(!label&&c=='-')return false;
  if(++label>63)return false;
 }
 return label&&host[length-1]!='-';
}
inline bool same_origin(char const* a,char const* b){auto n=authority_end(a);if(!n||authority_end(b)!=n)return false;for(size_t i=0;i<n;++i)if(a[i]!=b[i])return false;return true;}
inline bool allowed(char const* s,unsigned good,unsigned bad,unsigned cors){
 for(size_t n=0;s[n];++n)if(n>=2047||(unsigned char)s[n]<=32||(unsigned char)s[n]>=127||s[n]=='\\')return false;
 auto end=authority_end(s);if(!end||s[end]!='/')return false;
 size_t host_begin=8,host_end=end;unsigned port=443;
 for(size_t i=host_begin;i<end;++i)if(s[i]==':'){
  if(host_end!=end)return false;
  host_end=i;port=0;size_t digits=0;
  for(++i;i<end;++i){if(s[i]<'0'||s[i]>'9'||++digits>5)return false;port=port*10+unsigned(s[i]-'0');}
  if(!digits||!port)return false;
  break;
 }
 if(!valid_host(s+host_begin,host_end-host_begin))return false;
 if(port==443)return true;
 size_t host_length=host_end-host_begin;
 bool fixture=host_length==8;
 char const fixture_host[]="10.0.2.2";
 for(size_t i=0;fixture&&i<host_length;++i)fixture=s[host_begin+i]==fixture_host[i];
 return fixture&&(port==good||port==bad||port==cors);
}
inline bool redirect(unsigned status){return status==301||status==302||status==303||status==307||status==308;}
inline bool redirect_allowed(bool navigation,bool is_same_origin,bool target_is_allowed,unsigned hops){return target_is_allowed&&hops<=4&&(navigation||is_same_origin);}
inline bool method_is(char const* method,char const* expected){size_t n=0;for(;method[n]&&expected[n];++n)if(method[n]!=expected[n])return false;return method[n]==expected[n];}
inline bool redirect_to_get(unsigned status,char const* method){
 if(status==303)return !method_is(method,"GET")&&!method_is(method,"HEAD");
 return (status==301||status==302)&&method_is(method,"POST");
}
inline bool metadata(unsigned state,unsigned seq,unsigned expected,unsigned error,unsigned status,unsigned headers,unsigned body,unsigned cap){return state==1&&seq==expected&&!error&&status>=100&&status<=599&&headers<=16384&&body<=cap;}
}
