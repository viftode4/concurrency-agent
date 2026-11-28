#include <pthread.h>
#include <stdlib.h>

#define N_WORKERS 3
#define STEPS 20000

typedef struct {
    long committed_total;
    int last_actor;
} ledger_t;

static ledger_t g_ledger = {0, -1};
static pthread_mutex_t g_commit_lock = PTHREAD_MUTEX_INITIALIZER;
static int g_epoch = 0;

static void *worker(void *arg) {
    int id = (int)(long)arg;
    long local = 0;

    for (int i = 0; i < STEPS; i++) {
        local += (id + 1);

        if ((i % 64) == 0) {
            pthread_mutex_lock(&g_commit_lock);
            g_ledger.committed_total += local;
            g_ledger.last_actor = id;
            local = 0;
            pthread_mutex_unlock(&g_commit_lock);
        }

        if ((i % 17) == 0) {
            g_epoch++;
        }
    }
    return NULL;
}

static void *auditor(void *arg) {
    (void)arg;
    long observed = 0;
    int sample = 0;

    for (int i = 0; i < STEPS; i++) {
        pthread_mutex_lock(&g_commit_lock);
        observed += g_ledger.committed_total;
        pthread_mutex_unlock(&g_commit_lock);

        if ((i % 29) == 0) {
            sample ^= g_epoch;
        }
    }

    (void)observed;
    (void)sample;
    return NULL;
}

int main(void) {
    pthread_t w[N_WORKERS], a;

    for (int i = 0; i < N_WORKERS; i++) {
        pthread_create(&w[i], NULL, worker, (void *)(long)i);
    }
    pthread_create(&a, NULL, auditor, NULL);

    for (int i = 0; i < N_WORKERS; i++) {
        pthread_join(w[i], NULL);
    }
    pthread_join(a, NULL);
    return 0;
}
