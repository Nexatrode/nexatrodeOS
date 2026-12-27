/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stdint.h>

/* Obtain one cryptographically random block through the browser HTTPS worker's
 * isolated guest entropy capability. Returns zero and clears out on failure. */
int native_browser_entropy16(uint8_t out[16]);
