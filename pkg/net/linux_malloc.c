/* glibc grows the heap of a thread 128 KiB at a time, and every step takes a lock on the memory of the
 * whole program. With eight threads that took longer than the work they shared. Larger steps cost
 * nothing until the memory is used. This runs before `main`. */
#include <features.h>
#ifdef __GLIBC__
#include <malloc.h>

__attribute__((constructor)) static void grow_heaps_in_large_steps(void) {
    mallopt(M_TOP_PAD, 8 << 20);
    mallopt(M_TRIM_THRESHOLD, 256 << 20);
}
#endif
