/* Bucket B: transformed from sync02_bad.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_cond_wait, wrap_pthread_cond_signal, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define COND_SIGNAL(...) pthread_cond_signal(__VA_ARGS__)
#define COND_WAIT(...) pthread_cond_wait(__VA_ARGS__)
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



int sym_58a064;
pthread_mutex_t sym_c3a0cd;
pthread_cond_t sym_5a4674;
pthread_cond_t sym_88cb22;
void *sym_f0d4bd(void *sym_f7616b)
{
  int sym_6c2ed1 = 0;
  while (sym_6c2ed1 < 2)
  {
    MTX_LOCK(&sym_c3a0cd);
    while (sym_58a064 > 0)
      COND_WAIT(&sym_5a4674, &sym_c3a0cd);

    sym_58a064++;
    MTX_UNLOCK(&sym_c3a0cd);
    COND_SIGNAL(&sym_88cb22);
    sym_6c2ed1++;
  }

}

void *sym_a1da50(void *sym_f7616b)
{
  int sym_f9c25f = 0;
  while (sym_f9c25f < 2)
  {
    MTX_LOCK(&sym_c3a0cd);
    while (sym_58a064 == 0)
      COND_WAIT(&sym_88cb22, &sym_c3a0cd);

    sym_58a064--;
    MTX_UNLOCK(&sym_c3a0cd);
    COND_SIGNAL(&sym_5a4674);
    sym_f9c25f++;
  }

}

int main()
{
  pthread_t sym_d051ad;
  pthread_t sym_2ebbaf;
  sym_58a064 = 2;
  MTX_INIT(&sym_c3a0cd, 0);
  pthread_cond_init(&sym_5a4674, 0);
  pthread_cond_init(&sym_88cb22, 0);
  THR_CREATE(&sym_d051ad, 0, sym_f0d4bd, 0);
  THR_CREATE(&sym_2ebbaf, 0, sym_a1da50, 0);
  THR_JOIN(sym_d051ad, 0);
  THR_JOIN(sym_2ebbaf, 0);
  return 0;
}

