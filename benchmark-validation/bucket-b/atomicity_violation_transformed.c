/* Bucket B: transformed from atomicity_violation.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



int *sym_f6ddec = 0;
pthread_mutex_t sym_1d2c2b = PTHREAD_MUTEX_INITIALIZER;
void *sym_96ac20(void *sym_bf261b)
{
  MTX_LOCK(&sym_1d2c2b);
  if (sym_f6ddec == 0)
  {
    sym_f6ddec = (int *) malloc(sizeof(int));
    *sym_f6ddec = 42;
  }
  MTX_UNLOCK(&sym_1d2c2b);
  return 0;
}

void *sym_8c870d(void *sym_bf261b)
{
  if (sym_f6ddec != 0)
  {
    printf("Value: %d\n", *sym_f6ddec);
  }
  return 0;
}

void *sym_0b56b4(void *sym_bf261b)
{
  MTX_LOCK(&sym_1d2c2b);
  if (sym_f6ddec != 0)
  {
    free(sym_f6ddec);
    sym_f6ddec = 0;
  }
  MTX_UNLOCK(&sym_1d2c2b);
  return 0;
}

int main()
{
  pthread_t sym_1b9682;
  pthread_t sym_f84e2a;
  pthread_t sym_1fa28d;
  THR_CREATE(&sym_1b9682, 0, sym_96ac20, 0);
  THR_JOIN(sym_1b9682, 0);
  THR_CREATE(&sym_f84e2a, 0, sym_8c870d, 0);
  THR_CREATE(&sym_1fa28d, 0, sym_0b56b4, 0);
  THR_JOIN(sym_f84e2a, 0);
  THR_JOIN(sym_1fa28d, 0);
  return 0;
}

