/* Bucket B: transformed from lb.c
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



atomic_int sym_756f40 = 0;
atomic_int sym_9f354a = 0;
int sym_460e9a;
int sym_317aaa;
void *sym_3249dd(void *sym_fb8cf9)
{
  sym_460e9a = atomic_load_explicit(&sym_756f40, memory_order_relaxed);
  atomic_store_explicit(&sym_9f354a, 1, memory_order_relaxed);
  return 0;
}

void *sym_703c15(void *sym_fb8cf9)
{
  sym_317aaa = atomic_load_explicit(&sym_9f354a, memory_order_relaxed);
  atomic_store_explicit(&sym_756f40, 1, memory_order_relaxed);
  return 0;
}

int main()
{
  pthread_t sym_04870e;
  pthread_t sym_aedea0;
  THR_CREATE(&sym_04870e, 0, sym_3249dd, 0);
  THR_CREATE(&sym_aedea0, 0, sym_703c15, 0);
  THR_JOIN(sym_04870e, 0);
  THR_JOIN(sym_aedea0, 0);
  assert(!((sym_460e9a == 1) && (sym_317aaa == 1)));
  return 0;
}

