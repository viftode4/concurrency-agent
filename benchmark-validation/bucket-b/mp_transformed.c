/* Bucket B: transformed from mp.c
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



atomic_int sym_d78c44 = 0;
atomic_int sym_3dcf5d = 0;
int sym_e691d3;
int sym_3d4609;
void *sym_a3b965(void *sym_a32ed9)
{
  atomic_store_explicit(&sym_d78c44, 42, memory_order_relaxed);
  atomic_store_explicit(&sym_3dcf5d, 1, memory_order_relaxed);
  return 0;
}

void *sym_ae7f06(void *sym_a32ed9)
{
  sym_e691d3 = atomic_load_explicit(&sym_3dcf5d, memory_order_relaxed);
  sym_3d4609 = atomic_load_explicit(&sym_d78c44, memory_order_relaxed);
  return 0;
}

int main()
{
  pthread_t sym_b1ac8e;
  pthread_t sym_33626b;
  THR_CREATE(&sym_b1ac8e, 0, sym_a3b965, 0);
  THR_CREATE(&sym_33626b, 0, sym_ae7f06, 0);
  THR_JOIN(sym_b1ac8e, 0);
  THR_JOIN(sym_33626b, 0);
  assert(!((sym_e691d3 == 1) && (sym_3d4609 == 0)));
  return 0;
}

