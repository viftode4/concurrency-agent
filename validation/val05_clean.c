#include <pthread.h>
#include <stdlib.h>

#define N_THREADS 4
#define ITERS     500

static int g_accum = 0;
pthread_mutex_t mtx = PTHREAD_MUTEX_INITIALIZER;

void *accumulate(void *arg) {
    int local = 0;
    for (int i = 0; i < ITERS; i++)
        local += 1;

    pthread_mutex_lock(&mtx);
    g_accum += local;
    pthread_mutex_unlock(&mtx);
    return NULL;
}

int main(void) {
    pthread_t pool[N_THREADS];

    for (int i = 0; i < N_THREADS; i++)
        pthread_create(&pool[i], NULL, accumulate, NULL);

    for (int i = 0; i < N_THREADS; i++)
        pthread_join(pool[i], NULL);

    return 0;
}
