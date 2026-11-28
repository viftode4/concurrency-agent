/* Bucket B: transformed from iriw.c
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



atomic_int sym_e46c43 = 0;
atomic_int sym_c44330 = 0;
int sym_f182f4;
int sym_a44c21;
int sym_38854c;
int sym_a333b3;
void *sym_bed345(void *sym_d74492)
{
  atomic_store_explicit(&sym_e46c43, 1, memory_order_relaxed);
  return 0;
}

void *sym_c480e4(void *sym_d74492)
{
  atomic_store_explicit(&sym_c44330, 1, memory_order_relaxed);
  return 0;
}

void *sym_798e7d(void *sym_d74492)
{
  sym_f182f4 = atomic_load_explicit(&sym_e46c43, memory_order_relaxed);
  sym_a44c21 = atomic_load_explicit(&sym_c44330, memory_order_relaxed);
  return 0;
}

void *sym_529cf7(void *sym_d74492)
{
  sym_38854c = atomic_load_explicit(&sym_c44330, memory_order_relaxed);
  sym_a333b3 = atomic_load_explicit(&sym_e46c43, memory_order_relaxed);
  return 0;
}

int main()
{
  pthread_t sym_3a8a4e;
  pthread_t sym_79b897;
  pthread_t sym_2f62d0;
  pthread_t sym_67fc83;
  THR_CREATE(&sym_3a8a4e, 0, sym_bed345, 0);
  THR_CREATE(&sym_79b897, 0, sym_c480e4, 0);
  THR_CREATE(&sym_2f62d0, 0, sym_798e7d, 0);
  THR_CREATE(&sym_67fc83, 0, sym_529cf7, 0);
  THR_JOIN(sym_3a8a4e, 0);
  THR_JOIN(sym_79b897, 0);
  THR_JOIN(sym_2f62d0, 0);
  THR_JOIN(sym_67fc83, 0);
  assert(!((((sym_f182f4 == 1) && (sym_a44c21 == 0)) && (sym_38854c == 1)) && (sym_a333b3 == 0)));
  return 0;
}

