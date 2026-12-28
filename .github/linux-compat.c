/* As in Blood's tools/linux-glibc228-compat.c, look up the optional glibc 2.29
 * spawn action at runtime. Only the optional Azure CLI changes directory. */
#include <dlfcn.h>
#include <errno.h>
#include <spawn.h>
#include <sys/syscall.h>
#include <unistd.h>

/* glibc added getentropy in 2.25. Linux 3.17 already provides getrandom. */
int getentropy(void *buffer, size_t size) {
    if (size > 256) {
        errno = EIO;
        return -1;
    }
    while (size) {
        long n = syscall(SYS_getrandom, buffer, size, 0);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (!n) {
            errno = EIO;
            return -1;
        }
        buffer = (char *)buffer + n;
        size -= n;
    }
    return 0;
}

int __wrap_posix_spawn_file_actions_addchdir_np(posix_spawn_file_actions_t *actions,
                                               const char *path) {
    int (*change_dir)(posix_spawn_file_actions_t *, const char *) =
        dlsym(RTLD_DEFAULT, "posix_spawn_file_actions_addchdir_np");
    return change_dir ? change_dir(actions, path) : ENOSYS;
}
