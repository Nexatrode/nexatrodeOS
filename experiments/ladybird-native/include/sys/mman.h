/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <sys/types.h>
#define PROT_READ 1
#define PROT_WRITE 2
#define MAP_PRIVATE 2
#define MAP_ANONYMOUS 32
#define MAP_FAILED ((void*)-1)
#ifdef __cplusplus
extern "C" {
#endif
void* mmap(void*,size_t,int,int,int,off_t);
#ifdef __cplusplus
}
#endif
