/* Bucket B: transformed from mp_seqcst_clean.c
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



atomic_int sym_8108e8 = 0;
atomic_int sym_aebb2b = 0;
int sym_d096ba;
int sym_c9bf24;
void *sym_72b19b(void *sym_183723)
{
  atomic_store_explicit(&sym_8108e8, 42, memory_order_seq_cst);
  atomic_store_explicit(&sym_aebb2b, 1, memory_order_seq_cst);
  return 0;
}

void *sym_f69f59(void *sym_183723)
{
  sym_d096ba = atomic_load_explicit(&sym_aebb2b, memory_order_seq_cst);
  sym_c9bf24 = atomic_load_explicit(&sym_8108e8, memory_order_seq_cst);
  return 0;
}

int main()
{
  pthread_t sym_147662;
  pthread_t sym_4c9569;
  THR_CREATE(&sym_147662, 0, sym_72b19b, 0);
  THR_CREATE(&sym_4c9569, 0, sym_f69f59, 0);
  THR_JOIN(sym_147662, 0);
  THR_JOIN(sym_4c9569, 0);
  assert(!((sym_d096ba == 1) && (sym_c9bf24 == 0)));
  return 0;
}

