/* SPDX-License-Identifier: BSD-2-Clause */
#include <errno.h>
#include <stdint.h>
#include <sys/time.h>
#include <time.h>

uintptr_t native_rtc;
int native_monotonic_clock_gettime(clockid_t, struct timespec*);

int native_realtime_clock_gettime(clockid_t id, struct timespec* result)
{
    if (id != CLOCK_REALTIME
#ifdef CLOCK_REALTIME_COARSE
        && id != CLOCK_REALTIME_COARSE
#endif
    ) {
        errno = ENOTSUP;
        return -1;
    }
    if (!result || !native_rtc) {
        errno = result ? ENODEV : EFAULT;
        return -1;
    }

    result->tv_sec = (time_t)*(volatile uint32_t const*)native_rtc;
    result->tv_nsec = 0;
    return 0;
}

int native_realtime_gettimeofday(struct timeval* result, void* timezone)
{
    (void)timezone;
    if (!result)
        return 0;
    if (!native_rtc) {
        errno = ENODEV;
        return -1;
    }

    result->tv_sec = (time_t)*(volatile uint32_t const*)native_rtc;
    result->tv_usec = 0;
    return 0;
}

int clock_gettime(clockid_t id, struct timespec* result)
{
    if (id == CLOCK_MONOTONIC
#ifdef CLOCK_MONOTONIC_COARSE
        || id == CLOCK_MONOTONIC_COARSE
#endif
    )
        return native_monotonic_clock_gettime(id, result);
    return native_realtime_clock_gettime(id, result);
}

int gettimeofday(struct timeval* result, void* timezone)
{
    return native_realtime_gettimeofday(result, timezone);
}
