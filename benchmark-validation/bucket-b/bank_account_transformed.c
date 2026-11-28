/* Bucket B: transformed from bank_account.c
 * Transforms: rename_identifiers, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdio.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



int sym_f7223a = 100;
int sym_5da0d5 = 100;
void *sym_d54faf(void *sym_0d3918)
{
  for (int sym_54ac22 = 0; sym_54ac22 < 50; sym_54ac22++)
  {
    int sym_afd527 = 3;
    if (sym_f7223a >= sym_afd527)
    {
      sym_f7223a -= sym_afd527;
      sym_5da0d5 += sym_afd527;
    }
  }

  return 0;
}

void *sym_b2c0d8(void *sym_0d3918)
{
  for (int sym_54ac22 = 0; sym_54ac22 < 50; sym_54ac22++)
  {
    int sym_afd527 = 3;
    if (sym_5da0d5 >= sym_afd527)
    {
      sym_5da0d5 -= sym_afd527;
      sym_f7223a += sym_afd527;
    }
  }

  return 0;
}

int main()
{
  pthread_t sym_f51f57;
  pthread_t sym_ebc356;
  THR_CREATE(&sym_f51f57, 0, sym_d54faf, 0);
  THR_CREATE(&sym_ebc356, 0, sym_b2c0d8, 0);
  THR_JOIN(sym_f51f57, 0);
  THR_JOIN(sym_ebc356, 0);
  printf("Balance A: %d, Balance B: %d, Total: %d (expected 200)\n", sym_f7223a, sym_5da0d5, sym_f7223a + sym_5da0d5);
  return 0;
}

