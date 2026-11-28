/* Bucket B: transformed from sb_seqcst_clean.c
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



atomic_int sym_41bb68 = 0;
atomic_int sym_38f2e2 = 0;
int sym_87c9ee;
int sym_32d0aa;
void *sym_39c791(void *sym_aa2ed5)
{
  atomic_store_explicit(&sym_41bb68, 1, memory_order_seq_cst);
  sym_87c9ee = atomic_load_explicit(&sym_38f2e2, memory_order_seq_cst);
  return 0;
}

void *sym_d0e09a(void *sym_aa2ed5)
{
  atomic_store_explicit(&sym_38f2e2, 1, memory_order_seq_cst);
  sym_32d0aa = atomic_load_explicit(&sym_41bb68, memory_order_seq_cst);
  return 0;
}

int main()
{
  pthread_t sym_8f092c;
  pthread_t sym_6fa8aa;
  THR_CREATE(&sym_8f092c, 0, sym_39c791, 0);
  THR_CREATE(&sym_6fa8aa, 0, sym_d0e09a, 0);
  THR_JOIN(sym_8f092c, 0);
  THR_JOIN(sym_6fa8aa, 0);
  assert(!((sym_87c9ee == 0) && (sym_32d0aa == 0)));
  return 0;
}

