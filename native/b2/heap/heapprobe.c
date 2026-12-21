// LD_PRELOAD probe for a DISPOSABLE TypeDB container (glibc malloc). Reports live heap bytes, so that memory still in
// use can be told apart from memory the program freed but the allocator kept.
//   touch /tmp/heap.stat -> writes mallinfo2 to /tmp/heap.out
//   touch /tmp/heap.trim -> the same, then malloc_trim(0) (return free memory to the OS), then mallinfo2 again
#define _GNU_SOURCE
#include <malloc.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
static void put(FILE *f, const char *tag) {
  struct mallinfo2 m = mallinfo2();
  fprintf(f, "%s in_use=%zu free_kept=%zu mmapped=%zu arena=%zu\n", tag, m.uordblks + m.hblkhd, m.fordblks, m.hblkhd, m.arena);
}
static void *loop(void *x) {
  (void)x;
  for (;;) {
    usleep(50000);
    int trim = access("/tmp/heap.trim", F_OK) == 0;
    if (trim || access("/tmp/heap.stat", F_OK) == 0) {
      FILE *f = fopen("/tmp/heap.tmp", "w");
      if (f) { put(f, "before"); if (trim) { malloc_trim(0); put(f, "after_trim"); } fclose(f); rename("/tmp/heap.tmp", "/tmp/heap.out"); }
      unlink("/tmp/heap.trim"); unlink("/tmp/heap.stat");
    }
  }
  return 0;
}
__attribute__((constructor)) static void init(void) {
  char n[64] = ""; FILE *f = fopen("/proc/self/comm", "r");
  if (f) { if (!fgets(n, sizeof n, f)) n[0] = 0; fclose(f); }
  if (strncmp(n, "typedb_server", 13) == 0) { pthread_t t; pthread_create(&t, 0, loop, 0); }
}
