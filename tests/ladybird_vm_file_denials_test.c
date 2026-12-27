#define _DARWIN_C_SOURCE 1
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

int main(void)
{
    struct stat st;
    char const *paths[] = { "/private/test", "/", "/etc/passwd" };
    for (size_t i = 0; i < sizeof(paths) / sizeof(paths[0]); ++i) {
        errno = 0;
        assert(open(paths[i], O_RDONLY) == -1 && errno == EACCES);
        errno = 0;
        assert(stat(paths[i], &st) == -1 && errno == EACCES);
    }
    errno = 0;
    assert(dup(STDOUT_FILENO) == -1 && errno == EACCES);
    errno = 0;
    assert(dup(-1) == -1 && errno == EACCES);
    return 0;
}
