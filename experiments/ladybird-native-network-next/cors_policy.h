// SPDX-License-Identifier: BSD-2-Clause
#pragma once
namespace NativeCORS {
inline bool equal(char const* a,char const* b){if(!a||!b)return false;while(*a&&*a==*b){++a;++b;}return *a==*b;}
// Implements the origin/credentials response checks for a single header value.
inline bool allow(char const* allowed_origin,char const* request_origin,bool credentials,char const* allowed_credentials){
 if(!allowed_origin || !request_origin)return false;
 if(!credentials && equal(allowed_origin,"*"))return true;
 if(!equal(allowed_origin,request_origin))return false;
 return !credentials || equal(allowed_credentials,"true");
}
}
