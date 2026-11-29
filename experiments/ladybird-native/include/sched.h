/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
// Reaching a singleton's contention wait in this single-thread profile is a bug.
#ifdef __cplusplus
extern "C" {
#endif
int sched_yield(void);
#ifdef __cplusplus
}
#endif
