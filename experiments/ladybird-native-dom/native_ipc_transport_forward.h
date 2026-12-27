/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

// The native DOM compile profile keeps transport opaque. Actual cross-domain
// requests use the bounded Microkit adapter; upstream socket transport is not
// part of this target.
#include <LibIPC/Forward.h>
