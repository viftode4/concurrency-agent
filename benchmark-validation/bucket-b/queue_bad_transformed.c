/* Bucket B: transformed from queue_bad.c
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



typedef struct 
{
  int sym_9db6a0[20];
  int sym_807576;
  int sym_25a32d;
  int sym_c77fbf;
} sym_fa2fbd;
pthread_mutex_t sym_a9d929;
int sym_06ceac[20];
_Bool sym_e9995e;
_Bool sym_c08079;
sym_fa2fbd sym_425288;
int sym_46e44a(sym_fa2fbd *sym_bfcb6f)
{
  sym_bfcb6f->sym_807576 = 0;
  sym_bfcb6f->sym_25a32d = 0;
  sym_bfcb6f->sym_c77fbf = 0;
}

int sym_022e6c(sym_fa2fbd *sym_bfcb6f)
{
  if (sym_bfcb6f->sym_807576 == sym_bfcb6f->sym_25a32d)
  {
    printf("queue is empty\n");
    return -1;
  }
  else
    return 0;
}

int sym_723eb3(sym_fa2fbd *sym_bfcb6f)
{
  if (sym_bfcb6f->sym_c77fbf == 20)
  {
    printf("queue is full\n");
    return -2;
  }
  else
    return 0;
}

int sym_8a1dd9(sym_fa2fbd *sym_bfcb6f, int sym_1c78e8)
{
  sym_bfcb6f->sym_9db6a0[sym_bfcb6f->sym_25a32d] = sym_1c78e8;
  sym_bfcb6f->sym_c77fbf++;
  if (sym_bfcb6f->sym_25a32d == 20)
  {
    sym_bfcb6f->sym_25a32d = 1;
  }
  else
  {
    sym_bfcb6f->sym_25a32d++;
  }
  return 0;
}

int sym_cb2bec(sym_fa2fbd *sym_bfcb6f)
{
  int sym_1c78e8;
  sym_1c78e8 = sym_bfcb6f->sym_9db6a0[sym_bfcb6f->sym_807576];
  sym_bfcb6f->sym_c77fbf--;
  if (sym_bfcb6f->sym_807576 == 20)
  {
    sym_bfcb6f->sym_807576 = 1;
  }
  else
    sym_bfcb6f->sym_807576++;
  return sym_1c78e8;
}

void *sym_316cc8(void *sym_6be989)
{
  int sym_ddbe8a;
  int sym_90e66b;
  MTX_LOCK(&sym_a9d929);
  sym_ddbe8a = 0;
  assert(!sym_8a1dd9(&sym_425288, sym_ddbe8a));
  sym_06ceac[0] = sym_ddbe8a;
  assert(!sym_022e6c(&sym_425288));
  MTX_UNLOCK(&sym_a9d929);
  for (sym_90e66b = 0; sym_90e66b < (20 - 1); sym_90e66b++)
  {
    MTX_LOCK(&sym_a9d929);
    if (sym_e9995e)
    {
      sym_ddbe8a++;
      sym_8a1dd9(&sym_425288, sym_ddbe8a);
      sym_06ceac[sym_90e66b + 1] = sym_ddbe8a;
      sym_e9995e = 0;
      sym_c08079 = 1;
    }
    MTX_UNLOCK(&sym_a9d929);
  }

  return 0;
}

void *sym_50e563(void *sym_6be989)
{
  int sym_90e66b;
  for (sym_90e66b = 0; sym_90e66b < 20; sym_90e66b++)
  {
    MTX_LOCK(&sym_a9d929);
    if (sym_c08079)
    {
      assert(sym_cb2bec(&sym_425288) == sym_06ceac[sym_90e66b]);
      sym_c08079 = 0;
      sym_e9995e = 1;
    }
    MTX_UNLOCK(&sym_a9d929);
  }

  return 0;
}

int main(void)
{
  pthread_t sym_7beea0;
  pthread_t sym_b4b6f1;
  sym_e9995e = 1;
  sym_c08079 = 0;
  sym_46e44a(&sym_425288);
  assert(sym_022e6c(&sym_425288) == (-1));
  MTX_INIT(&sym_a9d929, 0);
  THR_CREATE(&sym_7beea0, 0, sym_316cc8, &sym_425288);
  THR_CREATE(&sym_b4b6f1, 0, sym_50e563, &sym_425288);
  THR_JOIN(sym_7beea0, 0);
  THR_JOIN(sym_b4b6f1, 0);
  return 0;
}

