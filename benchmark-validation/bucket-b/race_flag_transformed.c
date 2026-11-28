/* Bucket B: transformed from race_flag.c
 * Transforms: rename_identifiers, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <stdio.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



int sym_bbd3bb = 0;
int sym_8ee6fd = 0;
void *sym_d3e7f6(void *sym_74b6d5)
{
  sym_bbd3bb = 42;
  sym_8ee6fd = 1;
  return 0;
}

void *sym_5d6c0c(void *sym_74b6d5)
{
  while (sym_8ee6fd == 0)
  {
  }

  if (sym_bbd3bb != 42)
  {
    printf("BUG: data = %d, expected 42\n", sym_bbd3bb);
  }
  else
  {
    printf("OK: data = %d\n", sym_bbd3bb);
  }
  return 0;
}

int main()
{
  pthread_t sym_e0f4c9;
  pthread_t sym_b65747;
  THR_CREATE(&sym_b65747, 0, sym_5d6c0c, 0);
  THR_CREATE(&sym_e0f4c9, 0, sym_d3e7f6, 0);
  THR_JOIN(sym_e0f4c9, 0);
  THR_JOIN(sym_b65747, 0);
  return 0;
}

