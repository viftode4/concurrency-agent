/* Bucket B: transformed from sb.c
 * Transforms: rename_identifiers, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */


#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



atomic_int sym_b8b7d0 = 0;
atomic_int sym_6cb323 = 0;
int sym_a4c500;
int sym_352a4c;
void *sym_1b8a3c(void *sym_e1dae8)
{
  atomic_store_explicit(&sym_b8b7d0, 1, memory_order_relaxed);
  sym_a4c500 = atomic_load_explicit(&sym_6cb323, memory_order_relaxed);
  return 0;
}

void *sym_9cd675(void *sym_e1dae8)
{
  atomic_store_explicit(&sym_6cb323, 1, memory_order_relaxed);
  sym_352a4c = atomic_load_explicit(&sym_b8b7d0, memory_order_relaxed);
  return 0;
}

int main()
{
  pthread_t sym_2bf005;
  pthread_t sym_c9d17d;
  THR_CREATE(&sym_2bf005, 0, sym_1b8a3c, 0);
  THR_CREATE(&sym_c9d17d, 0, sym_9cd675, 0);
  THR_JOIN(sym_2bf005, 0);
  THR_JOIN(sym_c9d17d, 0);
  assert(!((sym_a4c500 == 0) && (sym_352a4c == 0)));
  return 0;
}

