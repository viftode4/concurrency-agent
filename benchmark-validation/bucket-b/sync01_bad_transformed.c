/* Bucket B: transformed from sync01_bad.c
 * Transforms: rename_identifiers, wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_cond_wait, wrap_pthread_cond_signal, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <stdio.h>
#include <pthread.h>

/* ── Wrapper macros (semantics-preserving transform) ── */
#define COND_SIGNAL(...) pthread_cond_signal(__VA_ARGS__)
#define COND_WAIT(...) pthread_cond_wait(__VA_ARGS__)
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



int sym_6b372d;
pthread_mutex_t sym_d94397;
pthread_cond_t sym_1764b9;
pthread_cond_t sym_71b789;
void *sym_03ade7(void *sym_5b60fb)
{
  MTX_LOCK(&sym_d94397);
  while (sym_6b372d > 0)
    COND_WAIT(&sym_1764b9, &sym_d94397);

  sym_6b372d++;
  MTX_UNLOCK(&sym_d94397);
  COND_SIGNAL(&sym_71b789);
}

void *sym_264bee(void *sym_5b60fb)
{
  MTX_LOCK(&sym_d94397);
  while (sym_6b372d == 0)
    COND_WAIT(&sym_71b789, &sym_d94397);

  MTX_UNLOCK(&sym_d94397);
  COND_SIGNAL(&sym_1764b9);
}

int main()
{
  pthread_t sym_689457;
  pthread_t sym_090e6b;
  sym_6b372d = 1;
  MTX_INIT(&sym_d94397, 0);
  pthread_cond_init(&sym_1764b9, 0);
  pthread_cond_init(&sym_71b789, 0);
  THR_CREATE(&sym_689457, 0, sym_03ade7, 0);
  THR_CREATE(&sym_090e6b, 0, sym_264bee, 0);
  THR_JOIN(sym_689457, 0);
  THR_JOIN(sym_090e6b, 0);
  return 0;
}

