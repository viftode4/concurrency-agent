/* Bucket B: transformed from deadlock_simple.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdio.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



pthread_mutex_t sym_11e881 = PTHREAD_MUTEX_INITIALIZER;
pthread_mutex_t sym_e2691f = PTHREAD_MUTEX_INITIALIZER;
int sym_3975ae = 0;
int sym_5835a1 = 0;
void *sym_f982cf(void *sym_a2b1f6)
{
  MTX_LOCK(&sym_11e881);
  sym_3975ae++;
  MTX_LOCK(&sym_e2691f);
  sym_5835a1++;
  MTX_UNLOCK(&sym_e2691f);
  MTX_UNLOCK(&sym_11e881);
  return 0;
}

void *sym_a67d6e(void *sym_a2b1f6)
{
  MTX_LOCK(&sym_e2691f);
  sym_5835a1++;
  MTX_LOCK(&sym_11e881);
  sym_3975ae++;
  MTX_UNLOCK(&sym_11e881);
  MTX_UNLOCK(&sym_e2691f);
  return 0;
}

int main()
{
  pthread_t sym_c3bcce;
  pthread_t sym_d16d4a;
  THR_CREATE(&sym_c3bcce, 0, sym_f982cf, 0);
  THR_CREATE(&sym_d16d4a, 0, sym_a67d6e, 0);
  THR_JOIN(sym_c3bcce, 0);
  THR_JOIN(sym_d16d4a, 0);
  printf("Done: a=%d, b=%d\n", sym_3975ae, sym_5835a1);
  return 0;
}

