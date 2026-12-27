/* SPDX-License-Identifier: BSD-2-Clause */
#include <stdint.h>
#include <stdio.h>
#include <sys/time.h>
#include <time.h>

extern uintptr_t native_rtc;
int native_monotonic_clock_gettime(clockid_t, struct timespec*);

int native_monotonic_clock_gettime(clockid_t id, struct timespec* result)
{
    if (id != CLOCK_MONOTONIC)
        return -1;
    result->tv_sec = 42;
    result->tv_nsec = 500;
    return 0;
}

int main(void)
{
    volatile uint32_t rtc_seconds = 1700000123;
    native_rtc = (uintptr_t)&rtc_seconds;

    struct timespec ts = { 0 };
    if (clock_gettime(CLOCK_REALTIME, &ts) != 0 || ts.tv_sec != rtc_seconds || ts.tv_nsec != 0)
        return 1;

    struct timeval tv = { 0 };
    if (gettimeofday(&tv, NULL) != 0 || tv.tv_sec != rtc_seconds || tv.tv_usec != 0)
        return 2;

    if (gettimeofday(NULL, NULL) != 0)
        return 3;

    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0 || ts.tv_sec != 42 || ts.tv_nsec != 500)
        return 4;

    puts("PASS read-only PL031 wall-clock bridge");
    return 0;
}
