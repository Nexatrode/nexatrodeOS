// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
#include <string.h>
namespace NativeHistory {
inline float safe_scroll(float n){return __builtin_isfinite(n)&&n>0?n:0;}
inline float clamp_scroll(float n,float maximum){maximum=safe_scroll(maximum);n=safe_scroll(n);return n>maximum?maximum:n;}
struct Entry {char url[2048]{};float scroll=0;};
class History {
 Entry entries[32]{};size_t count=0;int position=-1;
 static bool valid_url(char const* url){if(!url||!url[0])return false;for(size_t i=0;i<2048;++i)if(!url[i])return true;return false;}
public:
 size_t size()const{return count;}int index()const{return position;}
 bool can_back()const{return position>0;}bool can_forward()const{return position>=0&&size_t(position+1)<count;}
 Entry const* get(int index)const{return index>=0&&size_t(index)<count?&entries[index]:nullptr;}
 Entry const* current()const{return get(position);}
 void remember(float scroll){if(position>=0)entries[position].scroll=safe_scroll(scroll);}
 bool push(char const* url,float leaving){
  if(!valid_url(url))return false;
  char saved[2048];strcpy(saved,url);
  remember(leaving);count=size_t(position+1);
  if(count==32){for(size_t i=1;i<count;++i)entries[i-1]=entries[i];--count;--position;}
  auto& entry=entries[count++];strcpy(entry.url,saved);entry.scroll=0;position=int(count)-1;return true;
 }
 bool replace(char const* url,float scroll){
  if(!valid_url(url))return false;
  if(position<0)return push(url,0);
  memmove(entries[position].url,url,strlen(url)+1);entries[position].scroll=safe_scroll(scroll);return true;
 }
 bool traverse(int target,char const* final_url,float leaving){
  if(!get(target)||!valid_url(final_url))return false;
  remember(leaving);position=target;memmove(entries[position].url,final_url,strlen(final_url)+1);return true;
 }
};
class ScrollRestore {
 bool restoring=false;float wanted=0;
public:
 void begin(float value){wanted=safe_scroll(value);restoring=true;}
 void cancel(){restoring=false;}bool active()const{return restoring;}
 float resolve(float current,float maximum,bool settled){
  auto result=clamp_scroll(restoring?wanted:current,maximum);
  if(settled)restoring=false;return result;
 }
};
inline float reveal(float scroll,float maximum,float viewport,float top,float height){
 scroll=clamp_scroll(scroll,maximum);
 if(!__builtin_isfinite(top)||!__builtin_isfinite(height)||top<0||height<0||viewport<=0)return scroll;
 double wanted=scroll,bottom=double(top)+height;
 if(top<scroll || height+16>viewport)wanted=double(top)-8;
 else if(bottom>double(scroll)+viewport)wanted=bottom-viewport+8;
 auto limit=safe_scroll(maximum);return wanted<=0?0:wanted>=limit?limit:float(wanted);
}
}
