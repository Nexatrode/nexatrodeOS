// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
#include <initializer_list>
namespace HTTPSPolicy {
inline size_t authority_end(char const* s){size_t n=0;char const scheme[]="https://";for(;scheme[n];++n)if(s[n]!=scheme[n])return 0;for(;s[n]&&s[n]!='/';++n)if((unsigned char)s[n]<=32||s[n]=='\\'||s[n]=='@'||s[n]=='#'||s[n]=='?')return 0;return n;}
inline bool same_origin(char const* a,char const* b){auto n=authority_end(a);if(!n||authority_end(b)!=n)return false;for(size_t i=0;i<n;++i)if(a[i]!=b[i])return false;return true;}
inline bool allowed(char const* s,unsigned good,unsigned bad){
 for(size_t n=0;s[n];++n)if(n>=2047||(unsigned char)s[n]<=32||(unsigned char)s[n]>=127||s[n]=='\\')return false;
 auto end=authority_end(s);if(end<=8||s[end]!='/')return false;
 size_t colon=end;for(size_t i=8;i<end;++i){
  char ch=s[i];
  if(ch==':'){if(colon!=end)return false;colon=i;continue;}
  if(colon!=end){if(ch<'0'||ch>'9')return false;continue;}
  if(!((ch>='a'&&ch<='z')||(ch>='A'&&ch<='Z')||(ch>='0'&&ch<='9')||ch=='-'||ch=='.'))return false;
 }
 if(colon==8)return false;
 if(colon==end)return true;
 unsigned port=0;size_t digits=end-colon-1;if(!digits||digits>5)return false;
 for(size_t i=colon+1;i<end;++i)port=port*10+(s[i]-'0');
 if(port==443)return true;
 char const fixture[]="https://10.0.2.2";size_t i=0;while(fixture[i]&&s[i]==fixture[i])++i;
 return !fixture[i]&&i==colon&&(port==good||port==bad);
}
inline bool redirect_allowed(bool navigation,bool same_origin,bool target_allowed,unsigned hops){return target_allowed&&hops<=4&&(navigation||same_origin);}
inline bool redirect(unsigned status){return status==301||status==302||status==303||status==307||status==308;}
inline bool metadata(unsigned state,unsigned seq,unsigned expected,unsigned error,unsigned status,unsigned headers,unsigned body,unsigned cap){return state==1&&seq==expected&&!error&&status>=100&&status<=599&&headers<=16384&&body<=cap;}
}
