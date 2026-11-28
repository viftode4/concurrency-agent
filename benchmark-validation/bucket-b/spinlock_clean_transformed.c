/* Bucket B: transformed from spinlock_clean.c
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



atomic_int sym_9fed0f = 0;
int sym_0d0f72 = 0;
void sym_5f7f92(void)
{
  while (atomic_exchange_explicit(&sym_9fed0f, 1, memory_order_seq_cst) != 0)
    ;

}

void sym_aff91f(void)
{
  atomic_store_explicit(&sym_9fed0f, 0, memory_order_seq_cst);
}

void *sym_db4b4f(void *sym_b8f3a3)
{
  sym_5f7f92();
  sym_0d0f72 = 42;
  sym_aff91f();
  return 0;
}

void *sym_92283a(void *sym_b8f3a3)
{
  sym_5f7f92();
  int sym_569942 = sym_0d0f72;
  sym_aff91f();
  assert((sym_569942 == 0) || (sym_569942 == 42));
  return 0;
}

int main()
{
  pthread_t sym_193e09;
  pthread_t sym_5a6c88;
  THR_CREATE(&sym_193e09, 0, sym_db4b4f, 0);
  THR_CREATE(&sym_5a6c88, 0, sym_92283a, 0);
  THR_JOIN(sym_193e09, 0);
  THR_JOIN(sym_5a6c88, 0);
  return 0;
}

