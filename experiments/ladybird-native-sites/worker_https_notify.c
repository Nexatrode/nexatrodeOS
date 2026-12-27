/* SPDX-License-Identifier: BSD-2-Clause */
#include <microkit.h>

/* The worker PageClient's NativeHTTPS broker is built in its own PD. Its
 * request pages are private to that domain and the broker signals the shared
 * HTTPS service through the worker endpoint paired with service channel 6. */
void https_notify(void)
{
    microkit_dbg_puts("NEXA-WORKER|HTTPS-NOTIFY|channel=6\n");
    microkit_notify(6);
}
