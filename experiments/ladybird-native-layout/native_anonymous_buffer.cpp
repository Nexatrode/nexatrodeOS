// SPDX-License-Identifier: BSD-2-Clause
// Private, in-process AnonymousBuffer backend for the Nexatrode layout profile.
// It intentionally does not turn pointers into transferable OS handles.

#include <LibCore/AnonymousBuffer.h>
#include <AK/StdLibExtras.h>
#include <errno.h>
#include <stdlib.h>

namespace Core {

AnonymousBufferImpl::AnonymousBufferImpl(int fd, size_t size, void* data)
    : m_fd(fd)
    , m_size(size)
    , m_data(data)
{
}

ErrorOr<NonnullRefPtr<AnonymousBufferImpl>> AnonymousBufferImpl::create(size_t size)
{
    // AnonymousBuffer's contract is zero-filled new storage, matching the OS
    // anonymous-memory APIs used by Ladybird's upstream POSIX backends.
    auto* data = size ? calloc(size, 1) : nullptr;
    if (size && !data)
        return Error::from_errno(ENOMEM);

    auto* impl = new (nothrow) AnonymousBufferImpl(-2, size, data);
    if (!impl) {
        free(data);
        return Error::from_errno(ENOMEM);
    }
    return AK::adopt_nonnull_ref_or_enomem(impl);
}

ErrorOr<NonnullRefPtr<AnonymousBufferImpl>> AnonymousBufferImpl::create(int, size_t)
{
    // File descriptors and cross-domain handles are not part of this profile.
    return Error::from_errno(ENOTSUP);
}

ErrorOr<AnonymousBuffer> AnonymousBuffer::create_with_size(size_t size)
{
    auto impl = TRY(AnonymousBufferImpl::create(size));
    return AnonymousBuffer(move(impl));
}

ErrorOr<AnonymousBuffer> AnonymousBuffer::create_from_anon_fd(int, size_t)
{
    return Error::from_errno(ENOTSUP);
}

}
