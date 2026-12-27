/* SPDX-License-Identifier: BSD-2-Clause */
#include <microkit.h>
#include <stdint.h>

#ifndef BROWSER_VAULT_CHANNEL
#define BROWSER_VAULT_CHANNEL 4
#endif

int browser_vault_request(uint64_t label, uint64_t count,
    uint64_t const* arguments, uint64_t* reply_label, uint64_t* reply_count,
    uint64_t* results)
{
    if (count > 2 || !reply_label || !reply_count || !results)
        return 0;

    for (uint64_t i = 0; i < count; ++i)
        microkit_mr_set((unsigned int)i, (seL4_Word)arguments[i]);

    // Channel IDs are local to each endpoint. Desktop uses 4; mobile reserves
    // 4 for its HTTPS worker and compiles this adapter with channel 5.
    microkit_msginfo reply = microkit_ppcall(BROWSER_VAULT_CHANNEL,
        microkit_msginfo_new((seL4_Word)label, (seL4_Word)count));
    *reply_label = (uint64_t)microkit_msginfo_get_label(reply);
    *reply_count = (uint64_t)microkit_msginfo_get_count(reply);
    for (uint64_t i = 0; i < 6; ++i)
        results[i] = (uint64_t)microkit_mr_get((unsigned int)i);
    return 1;
}
