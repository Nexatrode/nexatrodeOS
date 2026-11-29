/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <stdint.h>
// Declaration-only transport types at the compile boundary. There is no socket
// implementation or transport capability in the native headless fixture.
typedef unsigned int socklen_t;
typedef uint16_t sa_family_t;
struct in_addr { uint32_t s_addr; };
struct in6_addr { unsigned char s6_addr[16]; };
struct sockaddr { sa_family_t sa_family; char sa_data[14]; };
struct sockaddr_in { sa_family_t sin_family; uint16_t sin_port; struct in_addr sin_addr; char sin_zero[8]; };
struct sockaddr_in6 { sa_family_t sin6_family; uint16_t sin6_port; uint32_t sin6_flowinfo; struct in6_addr sin6_addr; uint32_t sin6_scope_id; };
struct sockaddr_un { sa_family_t sun_family; char sun_path[108]; };
enum { AF_UNSPEC=0, AF_LOCAL=1, AF_UNIX=1, AF_INET=2, AF_INET6=10, SOCK_STREAM=1, SOCK_DGRAM=2 };
enum { MSG_NOSIGNAL=0x4000 };
