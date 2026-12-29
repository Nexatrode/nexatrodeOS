/* SPDX-License-Identifier: BSD-2-Clause */

#include <errno.h>
#include <microkit.h>
#include <sys/time.h>
#include <time.h>

/* The broker owns the RTC. These are the existing protected clock channels
 * in the desktop and mobile Microkit descriptions. */
#if defined(LADYBIRD_MOBILE_WINDOW)
enum { CLOCK_CHANNEL = 4 };
#else
enum { CLOCK_CHANNEL = 6 };
#endif

int __real_clock_gettime(clockid_t, struct timespec*);

static int wall_seconds(time_t* seconds)
{
    microkit_msginfo reply = microkit_ppcall(CLOCK_CHANNEL, microkit_msginfo_new(0x205, 0));
    if (microkit_msginfo_get_label(reply) != 0x100 || microkit_msginfo_get_count(reply) != 1) {
        errno = ENODEV;
        return -1;
    }
    *seconds = (time_t)microkit_mr_get(0);
    return 0;
}

int __wrap_clock_gettime(clockid_t id, struct timespec* result)
{
    if (id != CLOCK_REALTIME
#ifdef CLOCK_REALTIME_COARSE
        && id != CLOCK_REALTIME_COARSE
#endif
    )
        return __real_clock_gettime(id, result);
    if (!result) {
        errno = EFAULT;
        return -1;
    }
    if (wall_seconds(&result->tv_sec) != 0)
        return -1;
    result->tv_nsec = 0;
    return 0;
}

int __wrap_gettimeofday(struct timeval* result, void* timezone)
{
    (void)timezone;
    if (!result)
        return 0;
    if (wall_seconds(&result->tv_sec) != 0)
        return -1;
    result->tv_usec = 0;
    return 0;
}
