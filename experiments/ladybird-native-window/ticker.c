/* SPDX-License-Identifier: BSD-2-Clause
 * One-shot sDDF timer adapter for the disposable Ladybird browser profiles.
 * The ticker has no device, input, disk, network, or application-data authority.
 */
#include <microkit.h>

static void arm_next_tick(void)
{
    /* sDDF timer requests are expressed in nanoseconds. */
    microkit_mr_set(0, 10000000);
    (void)microkit_ppcall(1, microkit_msginfo_new(1, 1));
}

void init(void)
{
    arm_next_tick();
}

void notified(microkit_channel channel)
{
    if (channel != 1) {
        return;
    }

    microkit_notify(0);
    arm_next_tick();
}
