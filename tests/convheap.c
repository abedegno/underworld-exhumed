#include "BABL.C"
#include <assert.h>
#undef main
static char test_heap[0x10020];
int main(void) {
 char *first, *second, *tail;
 int32 total;
#ifdef UW1_TEST
 ovr093_0(test_heap);
 total = 0xffffL;
#else
 ovr095_0(test_heap);
 total = 0xfbffL;
#endif
 first = bab_malloc(128);
 second = bab_malloc(32);
 assert(first == test_heap + 8);
 assert(second == test_heap + 148);
 assert(TAG_SLOT(test_heap, 34) == TAG_VAL(first));
 assert(bab_malloc(0x10000L) == 0);
 /* An oversized request must leave the free block available. */
 tail = bab_malloc(total - 184 - 16);
 assert(tail == test_heap + 192);
 assert(free_list == 0);
 assert(bab_malloc(1) == 0);
 bab_free(second);
#ifdef UW1_TEST
 /* UW1 compares the data tag with the header and ignores this valid free. */
 assert(free_list == 0);
 assert(bab_malloc(32) == 0);
#else
 assert(bab_malloc(32) == second);
#endif
 return 0;
}
