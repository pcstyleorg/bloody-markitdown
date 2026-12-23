/* glibc grows the heap of a thread 128 KiB at a time, and every step takes a lock on the memory of the
 * whole program. With eight threads that took longer than the work they shared. Larger steps cost
 * nothing until the memory is used. This runs before `main`. */
#include <features.h>
#ifdef __GLIBC__
#include <errno.h>
#include <malloc.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/mman.h>
#include <unistd.h>

__attribute__((constructor)) static void grow_heaps_in_large_steps(void) {
    mallopt(M_TOP_PAD, 8 << 20);
    mallopt(M_TRIM_THRESHOLD, 256 << 20);
}

/* Most systems give pages of 2 MiB only to programs that ask. In 4 KiB pages, a table of 100 MB took
 * longer to page in than to write. Smaller blocks stay as they are, because huge pages would be
 * mostly unused in them. glibc has its own setting for this, but it covers every block and can only
 * be set from outside the program. */
#define LARGE_BLOCK ((size_t)4 << 20)

extern void *__libc_malloc(size_t);
extern void *__libc_realloc(void *, size_t);

/* Asks for the whole block. With part of it, the kernel would no longer see one mapping, and
 * `realloc` would copy the block instead of moving its pages. */
static void *in_huge_pages(void *block) {
    if (block) {
        uintptr_t page = (uintptr_t)getpagesize();
        uintptr_t from = (uintptr_t)block & -page;
        uintptr_t to = ((uintptr_t)block + malloc_usable_size(block) + page - 1) & -page;
        int error = errno;
        madvise((void *)from, to - from, MADV_HUGEPAGE);
        errno = error;
    }
    return block;
}

void *malloc(size_t size) {
    void *block = __libc_malloc(size);
    return __builtin_expect(size >= LARGE_BLOCK, 0) ? in_huge_pages(block) : block;
}

void *realloc(void *old, size_t size) {
    void *block = __libc_realloc(old, size);
    return __builtin_expect(size >= LARGE_BLOCK, 0) ? in_huge_pages(block) : block;
}
#endif
