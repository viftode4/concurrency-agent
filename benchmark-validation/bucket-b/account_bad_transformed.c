/* Bucket B: transformed from account_bad.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_create
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdio.h>
#include <assert.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)



pthread_mutex_t sym_b211f5;
int sym_f8e485;
int sym_2d30bd;
int sym_8d8556;
int sym_51af1d;
_Bool sym_d5e016 = 0;
_Bool sym_43a9ac = 0;
void *sym_8919ad(void *sym_d67ca7)
{
  MTX_LOCK(&sym_b211f5);
  sym_51af1d = sym_51af1d + sym_2d30bd;
  sym_d5e016 = 1;
  MTX_UNLOCK(&sym_b211f5);
}

void *sym_11aeb3(void *sym_d67ca7)
{
  MTX_LOCK(&sym_b211f5);
  sym_51af1d = sym_51af1d - sym_8d8556;
  sym_43a9ac = 1;
  MTX_UNLOCK(&sym_b211f5);
}

void *sym_3a09a6(void *sym_d67ca7)
{
  MTX_LOCK(&sym_b211f5);
  if (sym_d5e016 && sym_43a9ac)
    assert(sym_51af1d == ((sym_f8e485 - sym_2d30bd) - sym_8d8556));
  MTX_UNLOCK(&sym_b211f5);
}

int main()
{
  pthread_t sym_30735c;
  pthread_t sym_b8d3ca;
  pthread_t sym_daabaa;
  MTX_INIT(&sym_b211f5, 0);
  sym_f8e485 = 1;
  sym_2d30bd = 2;
  sym_8d8556 = 4;
  sym_51af1d = sym_f8e485;
  THR_CREATE(&sym_daabaa, 0, sym_3a09a6, 0);
  THR_CREATE(&sym_30735c, 0, sym_8919ad, 0);
  THR_CREATE(&sym_b8d3ca, 0, sym_11aeb3, 0);
  return 0;
}

