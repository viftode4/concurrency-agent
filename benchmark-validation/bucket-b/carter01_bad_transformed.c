/* Bucket B: transformed from carter01_bad.c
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



pthread_mutex_t sym_0ed3cd;
pthread_mutex_t sym_d595ce;
int sym_efb396 = 0;
int sym_99a548 = 0;
void *sym_45aaca(void *sym_7a26b3)
{
  MTX_LOCK(&sym_0ed3cd);
  sym_efb396++;
  if (sym_efb396 == 1)
    MTX_LOCK(&sym_d595ce);
  MTX_UNLOCK(&sym_0ed3cd);
  MTX_LOCK(&sym_0ed3cd);
  sym_efb396--;
  if (sym_efb396 == 0)
    MTX_UNLOCK(&sym_d595ce);
  MTX_UNLOCK(&sym_0ed3cd);
}

void *sym_877dcd(void *sym_7a26b3)
{
  MTX_LOCK(&sym_0ed3cd);
  sym_99a548++;
  if (sym_99a548 == 1)
    MTX_LOCK(&sym_d595ce);
  MTX_UNLOCK(&sym_0ed3cd);
  MTX_LOCK(&sym_0ed3cd);
  sym_99a548--;
  if (sym_99a548 == 0)
    MTX_UNLOCK(&sym_d595ce);
  MTX_UNLOCK(&sym_0ed3cd);
}

void *sym_036648(void *sym_7a26b3)
{
}

void *sym_b3a347(void *sym_7a26b3)
{
}

int main(void)
{
  MTX_INIT(&sym_0ed3cd, 0);
  MTX_INIT(&sym_d595ce, 0);
  pthread_t sym_6136a6;
  pthread_t sym_dbba4e;
  pthread_t sym_93e986;
  pthread_t sym_f7d965;
  THR_CREATE(&sym_6136a6, 0, sym_45aaca, 0);
  THR_CREATE(&sym_93e986, 0, sym_877dcd, 0);
  THR_CREATE(&sym_dbba4e, 0, sym_036648, 0);
  THR_CREATE(&sym_f7d965, 0, sym_b3a347, 0);
  THR_JOIN(sym_6136a6, 0);
  THR_JOIN(sym_93e986, 0);
  THR_JOIN(sym_dbba4e, 0);
  THR_JOIN(sym_f7d965, 0);
  return 0;
}

