/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stdint.h>
#include <stddef.h>

/* The worker service is a single-threaded Microkit protection domain. These
 * declarations provide the opaque storage types pulled in by upstream
 * request headers; they do not implement pthread synchronization. */
typedef uintptr_t pthread_t;
typedef struct { uintptr_t opaque[8]; } pthread_rwlock_t;

#ifdef __cplusplus
extern "C" {
#endif
pthread_t pthread_self(void);
int pthread_getname_np(pthread_t, char*, size_t);
int pthread_join(pthread_t, void**);
#ifdef __cplusplus
}
#endif
