/* Bucket B: transformed from race_simple.c
 * Transforms: rename_identifiers, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdio.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



int sym_f74edb = 0;
void *sym_ea0895(void *sym_6084bf)
{
  for (int sym_99c422 = 0; sym_99c422 < 100000; sym_99c422++)
  {
    sym_f74edb++;
  }

  return 0;
}

int main()
{
  pthread_t sym_b088d0;
  pthread_t sym_84471a;
  THR_CREATE(&sym_b088d0, 0, sym_ea0895, 0);
  THR_CREATE(&sym_84471a, 0, sym_ea0895, 0);
  THR_JOIN(sym_b088d0, 0);
  THR_JOIN(sym_84471a, 0);
  printf("Counter: %d (expected 200000)\n", sym_f74edb);
  return 0;
}

