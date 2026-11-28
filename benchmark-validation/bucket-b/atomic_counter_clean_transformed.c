/* Bucket B: transformed from atomic_counter_clean.c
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



atomic_int sym_d80557 = 0;
void *sym_c54728(void *sym_a0610a)
{
  for (int sym_f9e87c = 0; sym_f9e87c < 3; sym_f9e87c++)
  {
    atomic_fetch_add_explicit(&sym_d80557, 1, memory_order_seq_cst);
  }

  return 0;
}

int main()
{
  pthread_t sym_40d004;
  pthread_t sym_d297db;
  pthread_t sym_b83f0c;
  THR_CREATE(&sym_40d004, 0, sym_c54728, 0);
  THR_CREATE(&sym_d297db, 0, sym_c54728, 0);
  THR_CREATE(&sym_b83f0c, 0, sym_c54728, 0);
  THR_JOIN(sym_40d004, 0);
  THR_JOIN(sym_d297db, 0);
  THR_JOIN(sym_b83f0c, 0);
  int sym_bf4da5 = atomic_load_explicit(&sym_d80557, memory_order_seq_cst);
  assert(sym_bf4da5 == 9);
  return 0;
}

