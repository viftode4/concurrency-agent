/* Bucket B: transformed from seqlock_clean.c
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



atomic_int sym_656439 = 0;
atomic_int sym_3bcb67 = 0;
atomic_int sym_8024df = 0;
void *sym_d9255f(void *sym_fd5f9a)
{
  atomic_store_explicit(&sym_656439, 1, memory_order_seq_cst);
  atomic_store_explicit(&sym_3bcb67, 10, memory_order_relaxed);
  atomic_store_explicit(&sym_8024df, 20, memory_order_relaxed);
  atomic_store_explicit(&sym_656439, 2, memory_order_seq_cst);
  return 0;
}

void *sym_cdae40(void *sym_fd5f9a)
{
  int sym_5cb83a;
  int sym_0867cf;
  do
  {
    sym_5cb83a = atomic_load_explicit(&sym_656439, memory_order_seq_cst);
  }
  while (sym_5cb83a & 1);
  int sym_b3a26d = atomic_load_explicit(&sym_3bcb67, memory_order_relaxed);
  int sym_915aec = atomic_load_explicit(&sym_8024df, memory_order_relaxed);
  sym_0867cf = atomic_load_explicit(&sym_656439, memory_order_seq_cst);
  if ((sym_5cb83a == sym_0867cf) && (sym_5cb83a == 2))
  {
    assert((sym_b3a26d == 10) && (sym_915aec == 20));
  }
  return 0;
}

int main()
{
  pthread_t sym_93fcbe;
  pthread_t sym_c699f7;
  THR_CREATE(&sym_93fcbe, 0, sym_d9255f, 0);
  THR_CREATE(&sym_c699f7, 0, sym_cdae40, 0);
  THR_JOIN(sym_93fcbe, 0);
  THR_JOIN(sym_c699f7, 0);
  return 0;
}

