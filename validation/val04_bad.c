#include <pthread.h>
#include <stdlib.h>

#define N_WORKERS 4

pthread_mutex_t locks[N_WORKERS];
static int ledger[N_WORKERS];
static volatile int ready_count = 0;
pthread_mutex_t ready_mtx = PTHREAD_MUTEX_INITIALIZER;

void *worker(void *arg) {
    int id = (int)(long)arg;
    int next = (id + 1) % N_WORKERS;

    pthread_mutex_lock(&locks[id]);
    ledger[id] += 1;

    pthread_mutex_lock(&ready_mtx);
    ready_count++;
    pthread_mutex_unlock(&ready_mtx);

    while (ready_count < N_WORKERS)
        ;

    pthread_mutex_lock(&locks[next]);
    ledger[next] += ledger[id];
    pthread_mutex_unlock(&locks[next]);

    pthread_mutex_unlock(&locks[id]);
    return NULL;
}

int main(void) {
    pthread_t threads[N_WORKERS];

    for (int i = 0; i < N_WORKERS; i++) {
        pthread_mutex_init(&locks[i], NULL);
        ledger[i] = 0;
    }

    for (int i = 0; i < N_WORKERS; i++)
        pthread_create(&threads[i], NULL, worker, (void *)(long)i);

    for (int i = 0; i < N_WORKERS; i++)
        pthread_join(threads[i], NULL);

    for (int i = 0; i < N_WORKERS; i++)
        pthread_mutex_destroy(&locks[i]);

    return 0;
}
