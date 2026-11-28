/* Bucket B: transformed from simple1_clean.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_mutex_destroy, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <stdio.h>
#include <pthread.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_DESTROY(...) pthread_mutex_destroy(__VA_ARGS__)
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



int sym_e51b4c;
pthread_mutex_t sym_3e9bec;
void *sym_e3b1fb(void *sym_427993)
{
  MTX_LOCK(&sym_3e9bec);
  sym_e51b4c++;
  MTX_UNLOCK(&sym_3e9bec);
  return 0;
}

void *sym_c63f75(void *sym_427993)
{
  MTX_LOCK(&sym_3e9bec);
  sym_e51b4c++;
  MTX_UNLOCK(&sym_3e9bec);
  return 0;
}

int main()
{
  pthread_t sym_1d2529;
  pthread_t sym_ae4e75;
  pthread_t sym_f9b3a3;
  MTX_INIT(&sym_3e9bec, 0);
  THR_CREATE(&sym_1d2529, 0, sym_e3b1fb, 0);
  THR_CREATE(&sym_ae4e75, 0, sym_c63f75, 0);
  THR_JOIN(sym_1d2529, 0);
  THR_JOIN(sym_ae4e75, 0);
  MTX_DESTROY(&sym_3e9bec);
  return 0;
}

