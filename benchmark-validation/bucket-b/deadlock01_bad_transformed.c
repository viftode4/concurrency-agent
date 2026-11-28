/* Bucket B: transformed from deadlock01_bad.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



pthread_mutex_t sym_52caab;
pthread_mutex_t sym_54f61a;
int sym_4d1a5d = 1;
void *sym_1382e3(void *sym_1c2479)
{
  MTX_LOCK(&sym_52caab);
  MTX_LOCK(&sym_54f61a);
  sym_4d1a5d++;
  MTX_UNLOCK(&sym_54f61a);
  MTX_UNLOCK(&sym_52caab);
  return 0;
}

void *sym_e8841d(void *sym_1c2479)
{
  MTX_LOCK(&sym_54f61a);
  MTX_LOCK(&sym_52caab);
  sym_4d1a5d--;
  MTX_UNLOCK(&sym_52caab);
  MTX_UNLOCK(&sym_54f61a);
  return 0;
}

int main()
{
  pthread_t sym_7e1c95;
  pthread_t sym_0db7cc;
  MTX_INIT(&sym_52caab, 0);
  MTX_INIT(&sym_54f61a, 0);
  THR_CREATE(&sym_7e1c95, 0, sym_1382e3, 0);
  THR_CREATE(&sym_0db7cc, 0, sym_e8841d, 0);
  THR_JOIN(sym_7e1c95, 0);
  THR_JOIN(sym_0db7cc, 0);
  return 0;
}

