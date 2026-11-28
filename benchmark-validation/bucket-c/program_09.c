#include <pthread.h>

#define N_THREADS 4
#define LOOPS 5000

typedef struct {
    long total;
    int updates;
} stats_t;

static stats_t g_stats = {0, 0};
static pthread_mutex_t g_lock = PTHREAD_MUTEX_INITIALIZER;

static void apply_delta(long delta) {
    pthread_mutex_lock(&g_lock);
    g_stats.total += delta;
    g_stats.updates++;
    pthread_mutex_unlock(&g_lock);
}

static void *worker(void *arg) {
    int id = (int)(long)arg;
    long local = 0;
    for (int i = 0; i < LOOPS; i++) {
        local += (id + 1);
        if ((i % 100) == 99) {
            apply_delta(local);
            local = 0;
        }
    }
    if (local) {
        apply_delta(local);
    }
    return NULL;
}

int main(void) {
    pthread_t t[N_THREADS];
    for (int i = 0; i < N_THREADS; i++) {
        pthread_create(&t[i], NULL, worker, (void *)(long)i);
    }
    for (int i = 0; i < N_THREADS; i++) {
        pthread_join(t[i], NULL);
    }
    return 0;
}
