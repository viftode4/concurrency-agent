/* Bucket B: transformed from producer_consumer.c
 * Transforms: rename_identifiers, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdio.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



int sym_0354f9[8];
int sym_23d812 = 0;
void *sym_75a406(void *sym_e381cb)
{
  for (int sym_e545b7 = 0; sym_e545b7 < 100; sym_e545b7++)
  {
    if (sym_23d812 < 8)
    {
      sym_0354f9[sym_23d812] = sym_e545b7;
      sym_23d812++;
    }
  }

  return 0;
}

void *sym_0ad1c5(void *sym_e381cb)
{
  int sym_ebae3f = 0;
  for (int sym_e545b7 = 0; sym_e545b7 < 100; sym_e545b7++)
  {
    if (sym_23d812 > 0)
    {
      sym_23d812--;
      int sym_7f4177 = sym_0354f9[sym_23d812];
      sym_ebae3f++;
    }
  }

  printf("Consumed: %d items\n", sym_ebae3f);
  return 0;
}

int main()
{
  pthread_t sym_9cd1a2;
  pthread_t sym_98bff5;
  THR_CREATE(&sym_9cd1a2, 0, sym_75a406, 0);
  THR_CREATE(&sym_98bff5, 0, sym_0ad1c5, 0);
  THR_JOIN(sym_9cd1a2, 0);
  THR_JOIN(sym_98bff5, 0);
  printf("Final count: %d\n", sym_23d812);
  return 0;
}

