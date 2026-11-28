/* Bucket B: transformed from stack_bad.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_create, wrap_pthread_join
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
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



static int sym_39f951 = 0;
static unsigned int sym_df2914[10];
pthread_mutex_t sym_c7e59a;
_Bool sym_5ebc15 = 0;
void sym_2aa732(void)
{
  sym_39f951++;
}

void sym_ce7595(void)
{
  sym_39f951--;
}

int sym_a34c21(void)
{
  return sym_39f951;
}

int sym_ddf09f(void)
{
  (sym_39f951 == 0) ? (1) : (0);
}

int sym_bf3b32(unsigned int *sym_fb3b42, int sym_68dca6)
{
  if (sym_39f951 == 10)
  {
    printf("stack overflow\n");
    return -1;
  }
  else
  {
    sym_fb3b42[sym_a34c21()] = sym_68dca6;
    sym_2aa732();
  }
  return 0;
}

int sym_9520fa(unsigned int *sym_fb3b42)
{
  if (sym_a34c21() == 0)
  {
    printf("stack underflow\n");
    return -2;
  }
  else
  {
    sym_ce7595();
    return sym_fb3b42[sym_a34c21()];
  }
  return 0;
}

void *sym_96cfea(void *sym_51ba82)
{
  int sym_57b726;
  for (sym_57b726 = 0; sym_57b726 < 10; sym_57b726++)
  {
    MTX_LOCK(&sym_c7e59a);
    assert(sym_bf3b32(sym_df2914, sym_57b726) != (-1));
    sym_5ebc15 = 1;
    MTX_UNLOCK(&sym_c7e59a);
  }

}

void *sym_c0972f(void *sym_51ba82)
{
  int sym_57b726;
  for (sym_57b726 = 0; sym_57b726 < 10; sym_57b726++)
  {
    MTX_LOCK(&sym_c7e59a);
    if (sym_5ebc15)
      assert(sym_9520fa(sym_df2914) != (-2));
    MTX_UNLOCK(&sym_c7e59a);
  }

}

int main(void)
{
  pthread_t sym_7f1a6c;
  pthread_t sym_63f54d;
  MTX_INIT(&sym_c7e59a, 0);
  THR_CREATE(&sym_7f1a6c, 0, sym_96cfea, 0);
  THR_CREATE(&sym_63f54d, 0, sym_c0972f, 0);
  THR_JOIN(sym_7f1a6c, 0);
  THR_JOIN(sym_63f54d, 0);
  return 0;
}

