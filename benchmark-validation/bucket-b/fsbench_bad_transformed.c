/* Bucket B: transformed from fsbench_bad.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_mutex_destroy, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_DESTROY(...) pthread_mutex_destroy(__VA_ARGS__)
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



pthread_mutex_t sym_850064[26];
pthread_mutex_t sym_ad9ac9[26];
int sym_9c4cbf[26];
int sym_ed94b3[32];
pthread_t sym_94dba6[27];
void *sym_6f670e(void *sym_c44454)
{
  int sym_31f9ae;
  int sym_b60b70;
  int sym_b690b4;
  int sym_baaceb;
  sym_baaceb = *((int *) sym_c44454);
  assert((sym_baaceb >= 0) && (sym_baaceb < 27));
  sym_31f9ae = sym_baaceb % 32;
  assert((sym_31f9ae >= 0) && (sym_31f9ae < 26));
  MTX_LOCK(&sym_850064[sym_31f9ae]);
  if (sym_ed94b3[sym_31f9ae] == 0)
  {
    sym_b60b70 = (sym_31f9ae * 2) % 26;
    for (sym_b690b4 = 0; sym_b690b4 < (26 / 2); sym_b690b4++)
    {
      MTX_LOCK(&sym_ad9ac9[sym_b60b70]);
      if (!sym_9c4cbf[sym_b60b70])
      {
        sym_9c4cbf[sym_b60b70] = 1;
        sym_ed94b3[sym_31f9ae] = sym_b60b70 + 1;
        printf("  ");
        MTX_UNLOCK(&sym_ad9ac9[sym_b60b70]);
        break;
      }
      MTX_UNLOCK(&sym_ad9ac9[sym_b60b70]);
      sym_b60b70 = (sym_b60b70 + 1) % 26;
    }

  }
  assert((sym_31f9ae >= 0) && (sym_31f9ae < 26));
  MTX_UNLOCK(&sym_850064[sym_31f9ae]);
  pthread_exit(0);
}

int main()
{
  int sym_31f9ae;
  int sym_c44454[27];
  for (sym_31f9ae = 0; sym_31f9ae < 26; sym_31f9ae++)
  {
    MTX_INIT(&sym_850064[sym_31f9ae], 0);
    MTX_INIT(&sym_ad9ac9[sym_31f9ae], 0);
    sym_9c4cbf[sym_31f9ae] = 0;
  }

  for (sym_31f9ae = 0; sym_31f9ae < 27; sym_31f9ae++)
  {
    sym_c44454[sym_31f9ae] = sym_31f9ae;
    THR_CREATE(&sym_94dba6[sym_31f9ae], 0, sym_6f670e, &sym_c44454[sym_31f9ae]);
  }

  for (sym_31f9ae = 0; sym_31f9ae < 27; sym_31f9ae++)
    THR_JOIN(sym_94dba6[sym_31f9ae], 0);

  for (sym_31f9ae = 0; sym_31f9ae < 26; sym_31f9ae++)
  {
    MTX_DESTROY(&sym_850064[sym_31f9ae]);
    MTX_DESTROY(&sym_ad9ac9[sym_31f9ae]);
  }

  return 0;
}

