/* Bucket B: transformed from lazy01_bad.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <assert.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



pthread_mutex_t sym_747406;
int sym_5e163e = 0;
void *sym_23aada(void *sym_323b31)
{
  MTX_LOCK(&sym_747406);
  sym_5e163e++;
  MTX_UNLOCK(&sym_747406);
}

void *sym_2a64f4(void *sym_323b31)
{
  MTX_LOCK(&sym_747406);
  sym_5e163e += 2;
  MTX_UNLOCK(&sym_747406);
}

void *sym_5973c0(void *sym_323b31)
{
  MTX_LOCK(&sym_747406);
  if (sym_5e163e >= 3)
  {
    assert(0);
  }
  MTX_UNLOCK(&sym_747406);
}

int main()
{
  MTX_INIT(&sym_747406, 0);
  pthread_t sym_a3952b;
  pthread_t sym_89e512;
  pthread_t sym_96526e;
  THR_CREATE(&sym_a3952b, 0, sym_23aada, 0);
  THR_CREATE(&sym_89e512, 0, sym_2a64f4, 0);
  THR_CREATE(&sym_96526e, 0, sym_5973c0, 0);
  THR_JOIN(sym_a3952b, 0);
  THR_JOIN(sym_89e512, 0);
  THR_JOIN(sym_96526e, 0);
  return 0;
}

