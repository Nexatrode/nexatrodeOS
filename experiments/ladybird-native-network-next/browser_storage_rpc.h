/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stddef.h>
#include <stdint.h>

namespace NativeWeb {
bool browser_storage_load_snapshot(uint8_t* output, size_t capacity, size_t& length);
bool browser_storage_commit_snapshot(uint8_t const* bytes, size_t length);
void browser_storage_clear_transfer_page();
#ifdef NATIVE_BROWSER_STORAGE_FAILURE_TEST
bool browser_storage_test_fail_next_begin();
#endif
#ifdef NATIVE_BROWSER_STORAGE_COW_INTERRUPTION_TEST
bool browser_storage_test_interrupt_next_update(unsigned phase);
#endif
#ifdef NATIVE_BROWSER_STORAGE_CORRUPTION_TEST
bool browser_storage_test_profile_is_rejected_on_corruption();
#endif
}
