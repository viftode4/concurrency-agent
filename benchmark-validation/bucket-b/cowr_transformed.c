/* Bucket B: transformed from cowr.c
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



atomic_int sym_b4a4a4 = 0;
int sym_ba7b80;
void *sym_a85a2c(void *sym_2d6c73)
{
  atomic_store_explicit(&sym_b4a4a4, 1, memory_order_relaxed);
  sym_ba7b80 = atomic_load_explicit(&sym_b4a4a4, memory_order_relaxed);
  return 0;
}

void *sym_5be2e1(void *sym_2d6c73)
{
  atomic_store_explicit(&sym_b4a4a4, 2, memory_order_relaxed);
  return 0;
}

int main()
{
  pthread_t sym_2fe7b8;
  pthread_t sym_7366df;
  THR_CREATE(&sym_2fe7b8, 0, sym_a85a2c, 0);
  THR_CREATE(&sym_7366df, 0, sym_5be2e1, 0);
  THR_JOIN(sym_2fe7b8, 0);
  THR_JOIN(sym_7366df, 0);
  assert(sym_ba7b80 >= 1);
  return 0;
}

