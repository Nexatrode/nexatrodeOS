/* SPDX-License-Identifier: BSD-2-Clause */
/*
 * The browser VM has no ambient filesystem capability. Local files must be
 * supplied through a future explicit resource broker; these libc entry
 * points fail closed in the meantime.
 */
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <sys/stat.h>
#include <unistd.h>

int open(const char *path, int flags, ...)
{
    (void)path;
    (void)flags;
    errno = EACCES;
    return -1;
}

int stat(const char *path, struct stat *buffer)
{
    (void)path;
    (void)buffer;
    errno = EACCES;
    return -1;
}

int dup(int source_fd)
{
    (void)source_fd;
    errno = EACCES;
    return -1;
}
