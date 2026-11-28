/* Bucket B: transformed from bounded_buffer_clean.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_mutex_destroy, wrap_pthread_cond_wait, wrap_pthread_cond_signal, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <malloc.h>
#include <errno.h>
#include <pthread.h>
#include <sys/types.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define COND_SIGNAL(...) pthread_cond_signal(__VA_ARGS__)
#define COND_WAIT(...) pthread_cond_wait(__VA_ARGS__)
#define MTX_DESTROY(...) pthread_mutex_destroy(__VA_ARGS__)
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



typedef struct sym_b07d9b
{
  int sym_3038c4;
  pthread_mutex_t sym_cacf8b;
  pthread_cond_t sym_6e1556;
  pthread_cond_t sym_306bce;
  size_t sym_43f0a4;
  size_t sym_34b656;
  size_t sym_7393e8;
  size_t sym_75c24a;
  size_t sym_17899e;
  size_t sym_e64aa8;
  void **sym_18a554;
} sym_7fcf82;
int sym_1fad94(sym_7fcf82 *sym_2a8ea0, size_t sym_4a9030)
{
  int sym_e6e5ee = 0;
  if (sym_2a8ea0 == 0)
    return EINVAL;
  sym_2a8ea0->sym_3038c4 = 0xACDEFA;
  sym_e6e5ee = MTX_INIT(&sym_2a8ea0->sym_cacf8b, 0);
  if (sym_e6e5ee != 0)
    return sym_e6e5ee;
  sym_e6e5ee = pthread_cond_init(&sym_2a8ea0->sym_6e1556, 0);
  if (sym_e6e5ee != 0)
  {
    MTX_DESTROY(&sym_2a8ea0->sym_cacf8b);
    return sym_e6e5ee;
  }
  sym_e6e5ee = pthread_cond_init(&sym_2a8ea0->sym_306bce, 0);
  if (sym_e6e5ee != 0)
  {
    pthread_cond_destroy(&sym_2a8ea0->sym_6e1556);
    MTX_DESTROY(&sym_2a8ea0->sym_cacf8b);
    return sym_e6e5ee;
  }
  sym_2a8ea0->sym_43f0a4 = 0;
  sym_2a8ea0->sym_34b656 = sym_4a9030;
  sym_2a8ea0->sym_7393e8 = 0;
  sym_2a8ea0->sym_75c24a = 0;
  sym_2a8ea0->sym_18a554 = malloc(sym_4a9030 * (sizeof(void *)));
  if (sym_2a8ea0->sym_18a554 == 0)
  {
    MTX_DESTROY(&sym_2a8ea0->sym_cacf8b);
    pthread_cond_destroy(&sym_2a8ea0->sym_6e1556);
    pthread_cond_destroy(&sym_2a8ea0->sym_306bce);
    return ENOMEM;
  }
  memset(sym_2a8ea0->sym_18a554, 0, (sizeof(void *)) * sym_4a9030);
  sym_2a8ea0->sym_7393e8 = (sym_2a8ea0->sym_75c24a = 0);
  return 0;
}

int sym_d0ce8c(sym_7fcf82 *sym_2a8ea0)
{
  int sym_e6e5ee = 0;
  int sym_8e6822 = 0;
  int sym_614791 = 0;
  if ((sym_2a8ea0 == 0) || (sym_2a8ea0->sym_3038c4 != 0xACDEFA))
    return EINVAL;
  sym_e6e5ee = MTX_LOCK(&sym_2a8ea0->sym_cacf8b);
  if (sym_e6e5ee != 0)
    return sym_e6e5ee;
  sym_2a8ea0->sym_3038c4 = 0;
  sym_e6e5ee = MTX_UNLOCK(&sym_2a8ea0->sym_cacf8b);
  if (sym_e6e5ee != 0)
    return sym_e6e5ee;
  sym_e6e5ee = MTX_DESTROY(&sym_2a8ea0->sym_cacf8b);
  sym_8e6822 = pthread_cond_destroy(&sym_2a8ea0->sym_6e1556);
  sym_614791 = pthread_cond_destroy(&sym_2a8ea0->sym_306bce);
  int sym_1d5a71;
  if (sym_2a8ea0->sym_75c24a >= sym_2a8ea0->sym_7393e8)
  {
    for (sym_1d5a71 = sym_2a8ea0->sym_7393e8; sym_1d5a71 < sym_2a8ea0->sym_75c24a; sym_1d5a71++)
      free(sym_2a8ea0->sym_18a554[sym_1d5a71]);

  }
  else
  {
    for (sym_1d5a71 = sym_2a8ea0->sym_7393e8; sym_1d5a71 < sym_2a8ea0->sym_34b656; sym_1d5a71++)
      free(sym_2a8ea0->sym_18a554[sym_1d5a71]);

    for (sym_1d5a71 = 0; sym_1d5a71 < sym_2a8ea0->sym_75c24a; sym_1d5a71++)
      free(sym_2a8ea0->sym_18a554[sym_1d5a71]);

  }
  free(sym_2a8ea0->sym_18a554);
  return (sym_e6e5ee != 0) ? (sym_e6e5ee) : ((sym_8e6822 != 0) ? (sym_8e6822) : (sym_614791));
}

void sym_bacc0f(void *sym_eebc5c)
{
  sym_7fcf82 *sym_2a8ea0 = (sym_7fcf82 *) sym_eebc5c;
  sym_2a8ea0->sym_17899e--;
  MTX_UNLOCK(&sym_2a8ea0->sym_cacf8b);
}

void sym_108e6c(void *sym_eebc5c)
{
  sym_7fcf82 *sym_2a8ea0 = (sym_7fcf82 *) sym_eebc5c;
  sym_2a8ea0->sym_e64aa8--;
  MTX_UNLOCK(&sym_2a8ea0->sym_cacf8b);
}

int sym_295270(sym_7fcf82 *sym_2a8ea0, void *sym_6d0350)
{
  int sym_e6e5ee = 0;
  int sym_8e6822 = 0;
  int sym_614791 = 0;
  if ((sym_2a8ea0 == 0) || (sym_2a8ea0->sym_3038c4 != 0xACDEFA))
    return EINVAL;
  sym_e6e5ee = MTX_LOCK(&sym_2a8ea0->sym_cacf8b);
  if (sym_e6e5ee != 0)
    return sym_e6e5ee;
  if (((sym_2a8ea0->sym_75c24a + 1) % sym_2a8ea0->sym_34b656) == sym_2a8ea0->sym_7393e8)
  {
    sym_2a8ea0->sym_17899e++;
    while (((sym_2a8ea0->sym_75c24a + 1) % sym_2a8ea0->sym_34b656) == sym_2a8ea0->sym_7393e8)
    {
      sym_e6e5ee = COND_WAIT(&sym_2a8ea0->sym_6e1556, &sym_2a8ea0->sym_cacf8b);
      if (sym_e6e5ee != 0)
        break;
    }

    sym_2a8ea0->sym_17899e--;
  }
  if (sym_e6e5ee == 0)
  {
    sym_2a8ea0->sym_18a554[sym_2a8ea0->sym_75c24a] = sym_6d0350;
    sym_2a8ea0->sym_75c24a = (sym_2a8ea0->sym_75c24a + 1) % sym_2a8ea0->sym_34b656;
    if (sym_2a8ea0->sym_e64aa8 > 0)
    {
      sym_8e6822 = COND_SIGNAL(&sym_2a8ea0->sym_306bce);
    }
  }
  sym_614791 = MTX_UNLOCK(&sym_2a8ea0->sym_cacf8b);
  return (sym_e6e5ee == 0) ? (sym_614791) : (sym_e6e5ee);
}

int sym_6a7c96(sym_7fcf82 *sym_2a8ea0, void **sym_6d0350)
{
  int sym_e6e5ee = 0;
  int sym_8e6822 = 0;
  int sym_614791 = 0;
  if (((sym_2a8ea0 == 0) || (sym_6d0350 == 0)) || (sym_2a8ea0->sym_3038c4 != 0xACDEFA))
    return EINVAL;
  sym_e6e5ee = MTX_LOCK(&sym_2a8ea0->sym_cacf8b);
  if (sym_e6e5ee != 0)
    return sym_e6e5ee;
  if (sym_2a8ea0->sym_7393e8 == sym_2a8ea0->sym_75c24a)
  {
    sym_2a8ea0->sym_e64aa8++;
    pthread_cleanup_push(sym_108e6c, sym_2a8ea0);
    while (sym_2a8ea0->sym_7393e8 == sym_2a8ea0->sym_75c24a)
    {
      sym_e6e5ee = COND_WAIT(&sym_2a8ea0->sym_306bce, &sym_2a8ea0->sym_cacf8b);
      if (sym_e6e5ee != 0)
        break;
    }

    pthread_cleanup_pop(0);
    sym_2a8ea0->sym_e64aa8--;
  }
  if (sym_e6e5ee == 0)
  {
    *sym_6d0350 = sym_2a8ea0->sym_18a554[sym_2a8ea0->sym_7393e8];
    sym_2a8ea0->sym_7393e8 = (sym_2a8ea0->sym_7393e8 + 1) % sym_2a8ea0->sym_34b656;
    if (sym_2a8ea0->sym_17899e > 0)
    {
      sym_8e6822 = COND_SIGNAL(&sym_2a8ea0->sym_6e1556);
    }
  }
  sym_614791 = MTX_UNLOCK(&sym_2a8ea0->sym_cacf8b);
  return (sym_e6e5ee != 0) ? (sym_e6e5ee) : ((sym_8e6822 != 0) ? (sym_8e6822) : (sym_614791));
}

int sym_ad6408(sym_7fcf82 *sym_2a8ea0)
{
  int sym_e6e5ee = 0;
  int sym_0837d0;
  if ((sym_2a8ea0 == 0) || (sym_2a8ea0->sym_3038c4 != 0xACDEFA))
    return -1;
  sym_e6e5ee = MTX_LOCK(&sym_2a8ea0->sym_cacf8b);
  if (sym_e6e5ee != 0)
    return sym_e6e5ee;
  sym_0837d0 = (sym_2a8ea0->sym_75c24a == sym_2a8ea0->sym_7393e8) ? (1) : (0);
  sym_e6e5ee = MTX_UNLOCK(&sym_2a8ea0->sym_cacf8b);
  return (sym_e6e5ee == 0) ? (sym_0837d0) : (-1);
}

int sym_564c56(sym_7fcf82 *sym_2a8ea0)
{
  int sym_e6e5ee = 0;
  int sym_0837d0;
  if ((sym_2a8ea0 == 0) || (sym_2a8ea0->sym_3038c4 != 0xACDEFA))
    return -1;
  sym_e6e5ee = MTX_LOCK(&sym_2a8ea0->sym_cacf8b);
  if (sym_e6e5ee != 0)
    return sym_e6e5ee;
  sym_0837d0 = (((sym_2a8ea0->sym_75c24a + 1) % sym_2a8ea0->sym_34b656) == sym_2a8ea0->sym_7393e8) ? (1) : (0);
  sym_e6e5ee = MTX_UNLOCK(&sym_2a8ea0->sym_cacf8b);
  return (sym_e6e5ee == 0) ? (sym_0837d0) : (-1);
}

typedef struct sym_2f274e
{
  pthread_t sym_72dd0d;
  int sym_a780c9;
  sym_7fcf82 *sym_2a8ea0;
} sym_67224e;
void *sym_25feb0(void *sym_eebc5c)
{
  sym_67224e *sym_ad2d7d = (sym_67224e *) sym_eebc5c;
  int sym_1d5a71;
  int sym_8b1b83;
  int sym_746098;
  int sym_e6e5ee = 0;
  for (sym_1d5a71 = 0; sym_1d5a71 < 10; sym_1d5a71++)
  {
    sym_746098 = 'a' + (abs(rand()) % 26);
    sym_8b1b83 = sym_746098;
    sym_e6e5ee = sym_295270(sym_ad2d7d->sym_2a8ea0, (void *) ((int) sym_8b1b83));
    if (sym_e6e5ee != 0)
      fprintf(stderr, "producer %d: error_code = %d, %s\n", sym_ad2d7d->sym_a780c9, sym_e6e5ee, strerror(sym_e6e5ee));
    else
      fprintf(stdout, "producer %d -> %d\n", sym_ad2d7d->sym_a780c9, sym_746098);
    {
    }
    fflush(stdout);
  }

  return 0;
}

void *sym_62182d(void *sym_eebc5c)
{
  sym_67224e *sym_ad2d7d = (sym_67224e *) sym_eebc5c;
  int sym_1d5a71;
  int sym_746098;
  int sym_e6e5ee = 0;
  void *sym_8b1b83;
  for (sym_1d5a71 = 0; sym_1d5a71 < 10; sym_1d5a71++)
  {
    sym_e6e5ee = sym_6a7c96(sym_ad2d7d->sym_2a8ea0, &sym_8b1b83);
    if (sym_e6e5ee != 0)
      fprintf(stderr, "consumer %d: error code = %d %s\n", sym_ad2d7d->sym_a780c9, sym_e6e5ee, strerror(sym_e6e5ee));
    else
    {
      sym_746098 = (char) ((int) sym_8b1b83);
      fprintf(stdout, "\t\t\tconsumer %d <- %d\n", sym_ad2d7d->sym_a780c9, sym_746098);
    }
    fflush(stdout);
  }

  return 0;
}

int main(int sym_1a022c, char *sym_eadc51)
{
  sym_67224e sym_8cf065[5];
  sym_67224e sym_9c7c50[5];
  int sym_1d5a71;
  sym_7fcf82 sym_e5dae6;
  sym_1fad94(&sym_e5dae6, 3);
  for (sym_1d5a71 = 0; sym_1d5a71 < 5; sym_1d5a71++)
  {
    sym_8cf065[sym_1d5a71].sym_a780c9 = sym_1d5a71;
    sym_8cf065[sym_1d5a71].sym_2a8ea0 = &sym_e5dae6;
    THR_CREATE(&sym_8cf065[sym_1d5a71].sym_72dd0d, 0, sym_25feb0, (void *) (&sym_8cf065[sym_1d5a71]));
  }

  for (sym_1d5a71 = 0; sym_1d5a71 < 5; sym_1d5a71++)
  {
    sym_9c7c50[sym_1d5a71].sym_a780c9 = sym_1d5a71;
    sym_9c7c50[sym_1d5a71].sym_2a8ea0 = &sym_e5dae6;
    THR_CREATE(&sym_9c7c50[sym_1d5a71].sym_72dd0d, 0, sym_62182d, (void *) (&sym_9c7c50[sym_1d5a71]));
  }

  for (sym_1d5a71 = 0; sym_1d5a71 < 5; sym_1d5a71++)
    THR_JOIN(sym_8cf065[sym_1d5a71].sym_72dd0d, 0);

  for (sym_1d5a71 = 0; sym_1d5a71 < 5; sym_1d5a71++)
    THR_JOIN(sym_9c7c50[sym_1d5a71].sym_72dd0d, 0);

  sym_d0ce8c(&sym_e5dae6);
  return 0;
}

