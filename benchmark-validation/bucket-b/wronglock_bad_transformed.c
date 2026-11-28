/* Bucket B: transformed from wronglock_bad.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <assert.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



static int sym_60c817 = 1;
static int sym_594411 = 7;
static volatile int sym_7fe147 = 0;
pthread_mutex_t *sym_121196;
pthread_mutex_t *sym_77b272;
void sym_eed5ab(pthread_mutex_t *);
void sym_233eb8(pthread_mutex_t *);
void *sym_df61d9(void *sym_d6a6bd)
{
  sym_eed5ab(sym_121196);
  int sym_687c8a = sym_7fe147;
  sym_7fe147++;
  if (sym_7fe147 != (sym_687c8a + 1))
  {
    fprintf(stderr, "Bug Found!\n");
    assert(0);
  }
  sym_233eb8(sym_121196);
  return 0;
}

void *sym_d60d3e(void *sym_d6a6bd)
{
  sym_eed5ab(sym_77b272);
  sym_7fe147++;
  sym_233eb8(sym_77b272);
  return 0;
}

int main(int sym_eacfeb, char *sym_361fbf[])
{
  int sym_9ec742;
  int sym_c43552;
  if (sym_eacfeb != 1)
  {
    if (sym_eacfeb != 3)
    {
      fprintf(stderr, "./wronglock <param1> <param2>\n");
      exit(-1);
    }
    else
    {
      sscanf(sym_361fbf[1], "%d", &sym_60c817);
      sscanf(sym_361fbf[2], "%d", &sym_594411);
    }
  }
  sym_121196 = (pthread_mutex_t *) malloc(sizeof(pthread_mutex_t));
  sym_77b272 = (pthread_mutex_t *) malloc(sizeof(pthread_mutex_t));
  if (0 != (sym_c43552 = MTX_INIT(sym_121196, 0)))
  {
    fprintf(stderr, "pthread_mutex_init error: %d\n", sym_c43552);
    exit(-1);
  }
  if (0 != (sym_c43552 = MTX_INIT(sym_77b272, 0)))
  {
    fprintf(stderr, "pthread_mutex_init error: %d\n", sym_c43552);
    exit(-1);
  }
  pthread_t sym_626f84[sym_60c817];
  pthread_t sym_e5f6e9[sym_594411];
  for (sym_9ec742 = 0; sym_9ec742 < sym_60c817; sym_9ec742++)
  {
    if (0 != (sym_c43552 = THR_CREATE(&sym_626f84[sym_9ec742], 0, &sym_df61d9, 0)))
    {
      fprintf(stderr, "Error [%d] found creating num1 thread.\n", sym_c43552);
      exit(-1);
    }
  }

  for (sym_9ec742 = 0; sym_9ec742 < sym_594411; sym_9ec742++)
  {
    if (0 != (sym_c43552 = THR_CREATE(&sym_e5f6e9[sym_9ec742], 0, &sym_d60d3e, 0)))
    {
      fprintf(stderr, "Error [%d] found creating num2 thread.\n", sym_c43552);
      exit(-1);
    }
  }

  for (sym_9ec742 = 0; sym_9ec742 < sym_60c817; sym_9ec742++)
  {
    if (0 != (sym_c43552 = THR_JOIN(sym_626f84[sym_9ec742], 0)))
    {
      fprintf(stderr, "pthread join error: %d\n", sym_c43552);
      exit(-1);
    }
  }

  for (sym_9ec742 = 0; sym_9ec742 < sym_594411; sym_9ec742++)
  {
    if (0 != (sym_c43552 = THR_JOIN(sym_e5f6e9[sym_9ec742], 0)))
    {
      fprintf(stderr, "pthread join error: %d\n", sym_c43552);
      exit(-1);
    }
  }

  return 0;
}

void sym_eed5ab(pthread_mutex_t *sym_eed5ab)
{
  int sym_c43552;
  if (0 != (sym_c43552 = MTX_LOCK(sym_eed5ab)))
  {
    fprintf(stderr, "Got error %d from pthread_mutex_lock.\n", sym_c43552);
    exit(-1);
  }
}

void sym_233eb8(pthread_mutex_t *sym_eed5ab)
{
  int sym_c43552;
  if (0 != (sym_c43552 = MTX_UNLOCK(sym_eed5ab)))
  {
    fprintf(stderr, "Got error %d from pthread_mutex_unlock.\n", sym_c43552);
    exit(-1);
  }
}

