/* Bucket B: transformed from val05_clean.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdlib.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



static int sym_c82877 = 0;
pthread_mutex_t sym_9ccd9e = PTHREAD_MUTEX_INITIALIZER;
void *sym_d6589a(void *sym_689b1b)
{
  int sym_9d7a37 = 0;
  for (int sym_66b9a7 = 0; sym_66b9a7 < 500; sym_66b9a7++)
    sym_9d7a37 += 1;

  MTX_LOCK(&sym_9ccd9e);
  sym_c82877 += sym_9d7a37;
  MTX_UNLOCK(&sym_9ccd9e);
  return 0;
}

int main(void)
{
  pthread_t sym_584852[4];
  for (int sym_66b9a7 = 0; sym_66b9a7 < 4; sym_66b9a7++)
    THR_CREATE(&sym_584852[sym_66b9a7], 0, sym_d6589a, 0);

  for (int sym_66b9a7 = 0; sym_66b9a7 < 4; sym_66b9a7++)
    THR_JOIN(sym_584852[sym_66b9a7], 0);

  return 0;
}

