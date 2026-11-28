/* Bucket B: transformed from din_phil6_sat.c
 * Transforms: wrap_pthread_mutex_lock, wrap_pthread_mutex_unlock, wrap_pthread_mutex_init, wrap_pthread_create, wrap_pthread_join
 * Seed: 2026
 * Bug behavior preserved — surface patterns changed.
 */

#include <pthread.h>
#include <assert.h>
#include "common.inc"

/* ── Wrapper macros (semantics-preserving transform) ── */
#define MTX_INIT(...) pthread_mutex_init(__VA_ARGS__)
#define MTX_LOCK(...) pthread_mutex_lock(__VA_ARGS__)
#define MTX_UNLOCK(...) pthread_mutex_unlock(__VA_ARGS__)
#define THR_CREATE(...) pthread_create(__VA_ARGS__)
#define THR_JOIN(...) pthread_join(__VA_ARGS__)



#define N 6

//void __ESBMC_atomic_begin();
//void __ESBMC_atomic_end();
  
pthread_mutex_t  x[N];
int phil;

void *thread1(void *arg)
{
  int id, *aptr1, left, right;
  
  aptr1=(int *)arg;
  id=*aptr1;

  left=id;
  right=(id+1)%N;

  __ESBMC_atomic_begin();
  MTX_LOCK(&x[right]);
  MTX_LOCK(&x[left]);
  MTX_UNLOCK(&x[left]);
  MTX_UNLOCK(&x[right]);
  __ESBMC_atomic_end();

  __ESBMC_atomic_begin();
  ++phil;
  if (phil==N)
    assert(0);
  __ESBMC_atomic_end();
}

int main()
{
  int i;
  int arg[N];
  pthread_t trd_id[N];

  for(i=0; i<N; i++)
    MTX_INIT(&x[i], NULL);

  for(i=0; i<N; i++)
  {
    arg[i]=i;
    THR_CREATE(&trd_id[i], 0, thread1, &arg[i]);
  }
   
  for(i=0; i<N; i++)
    THR_JOIN(trd_id[i], 0);
             
  return 0;
}

