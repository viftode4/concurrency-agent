/* Bucket B: transformed from arithmetic_prog_bad.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_cond_wait, wrap_pthread_cond_signal, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <assert.h>
#include <stdio.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define COND_SIGNAL(...) pthread_cond_signal(__VA_ARGS__)
#define COND_WAIT(...) pthread_cond_wait(__VA_ARGS__)
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



int sym_c2a1a7;
unsigned long sym_55d0aa;
int sym_10b355;
pthread_mutex_t sym_d8d583;
pthread_cond_t sym_060273;
pthread_cond_t sym_e25520;
void *sym_b8be65(void *sym_53ed91)
{
  int sym_fed741;
  sym_fed741 = 0;
  while (sym_fed741 < 3)
  {
    MTX_LOCK(&sym_d8d583);
    while (sym_c2a1a7 > 0)
      COND_WAIT(&sym_060273, &sym_d8d583);

    sym_c2a1a7++;
    printf("produce ....%d\n", sym_fed741);
    MTX_UNLOCK(&sym_d8d583);
    COND_SIGNAL(&sym_e25520);
    sym_fed741++;
  }

}

void *sym_aaa94c(void *sym_53ed91)
{
  int sym_931470;
  sym_931470 = 0;
  while (sym_931470 < 3)
  {
    MTX_LOCK(&sym_d8d583);
    while (sym_c2a1a7 == 0)
      COND_WAIT(&sym_e25520, &sym_d8d583);

    sym_55d0aa = sym_55d0aa + sym_931470;
    printf("total ....%ld\n", sym_55d0aa);
    sym_c2a1a7--;
    printf("consume ....%d\n", sym_931470);
    MTX_UNLOCK(&sym_d8d583);
    COND_SIGNAL(&sym_060273);
    sym_931470++;
  }

  sym_55d0aa = sym_55d0aa + sym_931470;
  printf("total ....%ld\n", sym_55d0aa);
  sym_10b355 = 1;
}

int main(void)
{
  pthread_t sym_31b919;
  pthread_t sym_f0f932;
  sym_c2a1a7 = 0;
  sym_55d0aa = 0;
  MTX_INIT(&sym_d8d583, 0);
  pthread_cond_init(&sym_060273, 0);
  pthread_cond_init(&sym_e25520, 0);
  THR_CREATE(&sym_31b919, 0, sym_b8be65, 0);
  THR_CREATE(&sym_f0f932, 0, sym_aaa94c, 0);
  THR_JOIN(sym_31b919, 0);
  THR_JOIN(sym_f0f932, 0);
  if (sym_10b355)
    assert(sym_55d0aa != ((3 * (3 + 1)) / 2));
  return 0;
}

