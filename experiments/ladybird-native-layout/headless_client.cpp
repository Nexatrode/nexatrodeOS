/* SPDX-License-Identifier: BSD-2-Clause */
#include "headless_page.h"
namespace NativeWeb {
GC_DEFINE_ALLOCATOR(HeadlessPageClient);
void HeadlessPageClient::request_file(Web::FileRequest request)
{
    // Report actual unavailability through the caller's callback, never a fake fd.
    request.on_file_request_finish(Error::from_errno(ENOTSUP));
}
}
