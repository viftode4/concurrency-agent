/* Bucket B: transformed from val06_clean.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_cond_wait, wrap_pthread_cond_signal, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdlib.h>
#include <string.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define COND_SIGNAL(...) pthread_cond_signal(__VA_ARGS__)
#define COND_WAIT(...) pthread_cond_wait(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



static int sym_46db62[8];
static int sym_698ba9 = 0;
static int sym_fb3211 = 0;
static int sym_c40b22 = 0;
pthread_mutex_t sym_a5e0c8 = PTHREAD_MUTEX_INITIALIZER;
pthread_cond_t sym_3168de = PTHREAD_COND_INITIALIZER;
pthread_cond_t sym_3d76b8 = PTHREAD_COND_INITIALIZER;
void *sym_4f9456(void *sym_06dd0c)
{
  int sym_48b27d = (int) ((long) sym_06dd0c);
  for (int sym_9aadc5 = 0; sym_9aadc5 < 10; sym_9aadc5++)
  {
    MTX_LOCK(&sym_a5e0c8);
    while (sym_698ba9 == 8)
      COND_WAIT(&sym_3168de, &sym_a5e0c8);

    sym_46db62[sym_fb3211] = (sym_48b27d * 100) + sym_9aadc5;
    sym_fb3211 = (sym_fb3211 + 1) % 8;
    sym_698ba9++;
    COND_SIGNAL(&sym_3d76b8);
    MTX_UNLOCK(&sym_a5e0c8);
  }

  return 0;
}

void *sym_e72715(void *sym_06dd0c)
{
  for (int sym_9aadc5 = 0; sym_9aadc5 < 10; sym_9aadc5++)
  {
    MTX_LOCK(&sym_a5e0c8);
    while (sym_698ba9 == 0)
      COND_WAIT(&sym_3d76b8, &sym_a5e0c8);

    int sym_3b1b9e = sym_46db62[sym_c40b22];
    sym_c40b22 = (sym_c40b22 + 1) % 8;
    sym_698ba9--;
    (void) sym_3b1b9e;
    COND_SIGNAL(&sym_3168de);
    MTX_UNLOCK(&sym_a5e0c8);
  }

  return 0;
}

int main(void)
{
  pthread_t sym_f5238a[2];
  pthread_t sym_2c694c[2];
  memset(sym_46db62, 0, sizeof(sym_46db62));
  for (int sym_9aadc5 = 0; sym_9aadc5 < 2; sym_9aadc5++)
    THR_CREATE(&sym_f5238a[sym_9aadc5], 0, sym_4f9456, (void *) ((long) sym_9aadc5));

  for (int sym_9aadc5 = 0; sym_9aadc5 < 2; sym_9aadc5++)
    THR_CREATE(&sym_2c694c[sym_9aadc5], 0, sym_e72715, (void *) ((long) sym_9aadc5));

  for (int sym_9aadc5 = 0; sym_9aadc5 < 2; sym_9aadc5++)
    THR_JOIN(sym_f5238a[sym_9aadc5], 0);

  for (int sym_9aadc5 = 0; sym_9aadc5 < 2; sym_9aadc5++)
    THR_JOIN(sym_2c694c[sym_9aadc5], 0);

  return 0;
}

