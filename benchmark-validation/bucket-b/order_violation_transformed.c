/* Bucket B: transformed from order_violation.c
 * Transforms: rename_identifiers, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



typedef struct 
{
  int *sym_b9c8bb;
  int sym_1e60a7;
} sym_17e119;
sym_17e119 sym_97c8ee = {0, 0};
void *sym_bc4300(void *sym_a20d55)
{
  sym_97c8ee.sym_b9c8bb = (int *) malloc(10 * (sizeof(int)));
  sym_97c8ee.sym_1e60a7 = 10;
  for (int sym_e4d2bc = 0; sym_e4d2bc < 10; sym_e4d2bc++)
  {
    sym_97c8ee.sym_b9c8bb[sym_e4d2bc] = sym_e4d2bc * sym_e4d2bc;
  }

  return 0;
}

void *sym_7bed1a(void *sym_a20d55)
{
  int sym_da4b43 = 0;
  for (int sym_e4d2bc = 0; sym_e4d2bc < sym_97c8ee.sym_1e60a7; sym_e4d2bc++)
  {
    sym_da4b43 += sym_97c8ee.sym_b9c8bb[sym_e4d2bc];
  }

  printf("Sum: %d\n", sym_da4b43);
  return 0;
}

int main()
{
  pthread_t sym_678ce4;
  pthread_t sym_12a78a;
  THR_CREATE(&sym_678ce4, 0, sym_bc4300, 0);
  THR_CREATE(&sym_12a78a, 0, sym_7bed1a, 0);
  THR_JOIN(sym_678ce4, 0);
  THR_JOIN(sym_12a78a, 0);
  if (sym_97c8ee.sym_b9c8bb)
    free(sym_97c8ee.sym_b9c8bb);
  return 0;
}

