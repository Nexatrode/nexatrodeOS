/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#ifdef __cplusplus
extern "C" {
#endif
typedef unsigned long jmp_buf[21];
int setjmp(jmp_buf) __attribute__((returns_twice));
void longjmp(jmp_buf,int) __attribute__((noreturn));
#ifdef __cplusplus
}
#endif
