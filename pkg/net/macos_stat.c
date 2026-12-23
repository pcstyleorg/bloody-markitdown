/* On Intel Macs the plain names of these calls fill in the `struct stat` of Mac OS X 10.5, and the
 * current one has names that end in `$INODE64`. Blood 0.0.19 calls the plain names and reads the
 * current struct (https://github.com/anomalyco/blood/issues/2386), so it takes some files for
 * directories. The linker prefers these definitions to the system's. */
#ifdef __x86_64__
#include <fcntl.h>
#include <sys/stat.h>

int plain_stat(const char *path, struct stat *st) __asm("_stat");
int plain_lstat(const char *path, struct stat *st) __asm("_lstat");
int plain_fstat(int fd, struct stat *st) __asm("_fstat");
int plain_fstatat(int dir, const char *path, struct stat *st, int flags) __asm("_fstatat");

int plain_stat(const char *path, struct stat *st) { return stat(path, st); }
int plain_lstat(const char *path, struct stat *st) { return lstat(path, st); }
int plain_fstat(int fd, struct stat *st) { return fstat(fd, st); }
int plain_fstatat(int dir, const char *path, struct stat *st, int flags) { return fstatat(dir, path, st, flags); }
#endif
