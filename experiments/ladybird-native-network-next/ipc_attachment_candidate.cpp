/*
 * SPDX-License-Identifier: BSD-2-Clause
 *
 * Candidate-only attachment guard for the one-agent Ladybird integration.
 * Cross-agent file/capability passing must be implemented through native IPC.
 */
#include <AK/Assertions.h>
#include <LibIPC/Attachment.h>

namespace IPC {

Attachment::Attachment(Attachment&& other)
    : m_fd(exchange(other.m_fd, -1))
{
    VERIFY(m_fd == -1);
}

Attachment& Attachment::operator=(Attachment&& other)
{
    if (this != &other) {
        VERIFY(m_fd == -1);
        m_fd = exchange(other.m_fd, -1);
        VERIFY(m_fd == -1);
    }
    return *this;
}

Attachment::~Attachment()
{
    VERIFY(m_fd == -1);
}

Attachment Attachment::from_fd(int)
{
    VERIFY_NOT_REACHED();
}

int Attachment::to_fd()
{
    VERIFY_NOT_REACHED();
}

}

