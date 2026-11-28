/* Bucket B: transformed from mp_fixed_clean.c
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



atomic_int sym_348141 = 0;
atomic_int sym_34d0b7 = 0;
int sym_cd0375;
int sym_97f5c1;
void *sym_398512(void *sym_3e72a3)
{
  atomic_store_explicit(&sym_348141, 42, memory_order_relaxed);
  atomic_store_explicit(&sym_34d0b7, 1, memory_order_release);
  return 0;
}

void *sym_9c0534(void *sym_3e72a3)
{
  sym_cd0375 = atomic_load_explicit(&sym_34d0b7, memory_order_acquire);
  if (sym_cd0375 == 1)
  {
    sym_97f5c1 = atomic_load_explicit(&sym_348141, memory_order_relaxed);
  }
  return 0;
}

int main()
{
  pthread_t sym_57b3e0;
  pthread_t sym_64d1a5;
  THR_CREATE(&sym_57b3e0, 0, sym_398512, 0);
  THR_CREATE(&sym_64d1a5, 0, sym_9c0534, 0);
  THR_JOIN(sym_57b3e0, 0);
  THR_JOIN(sym_64d1a5, 0);
  assert(!((sym_cd0375 == 1) && (sym_97f5c1 == 0)));
  return 0;
}

