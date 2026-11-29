/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <stdint.h>
#include <stddef.h>
// Logging metadata for the sole mutator. No thread creation or lock API.
typedef uintptr_t pthread_t;
#ifdef __cplusplus
extern "C" {
#endif
pthread_t pthread_self(void);
int pthread_getname_np(pthread_t,char*,size_t);
#ifdef __cplusplus
}
#endif
