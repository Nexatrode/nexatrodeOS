/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include_next <sys/mman.h>
#define PROT_NONE 0
#define PROT_EXEC 4
#define MAP_SHARED 1
#ifdef __cplusplus
extern "C" {
#endif
int munmap(void*,size_t);
int mprotect(void*,size_t,int);
#ifdef __cplusplus
}
#endif
