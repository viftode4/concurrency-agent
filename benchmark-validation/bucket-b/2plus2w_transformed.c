/* Bucket B: transformed from 2plus2w.c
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



atomic_int sym_03556f = 0;
atomic_int sym_5bc49d = 0;
void *sym_57ec49(void *sym_65f293)
{
  atomic_store_explicit(&sym_03556f, 1, memory_order_relaxed);
  atomic_store_explicit(&sym_5bc49d, 2, memory_order_relaxed);
  return 0;
}

void *sym_422d91(void *sym_65f293)
{
  atomic_store_explicit(&sym_5bc49d, 1, memory_order_relaxed);
  atomic_store_explicit(&sym_03556f, 2, memory_order_relaxed);
  return 0;
}

int main()
{
  pthread_t sym_2afd2a;
  pthread_t sym_4ed33f;
  THR_CREATE(&sym_2afd2a, 0, sym_57ec49, 0);
  THR_CREATE(&sym_4ed33f, 0, sym_422d91, 0);
  THR_JOIN(sym_2afd2a, 0);
  THR_JOIN(sym_4ed33f, 0);
  int sym_eba592 = atomic_load_explicit(&sym_03556f, memory_order_seq_cst);
  int sym_e8656b = atomic_load_explicit(&sym_5bc49d, memory_order_seq_cst);
  assert(!((sym_eba592 == 1) && (sym_e8656b == 1)));
  return 0;
}

