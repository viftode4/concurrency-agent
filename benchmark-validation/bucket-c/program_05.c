#include <pthread.h>

static pthread_mutex_t m_queue = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t m_stats = PTHREAD_MUTEX_INITIALIZER;
static int g_jobs = 1;
static int g_processed = 0;

static void *consumer(void *arg) {
    (void)arg;
    pthread_mutex_lock(&m_queue);
    if (g_jobs > 0) {
        pthread_mutex_lock(&m_stats);
        g_jobs--;
        g_processed++;
        pthread_mutex_unlock(&m_stats);
    }
    pthread_mutex_unlock(&m_queue);
    return NULL;
}

static void *rebalance(void *arg) {
    (void)arg;
    pthread_mutex_lock(&m_stats);
    pthread_mutex_lock(&m_queue);
    if (g_processed > 0) {
        g_jobs += g_processed;
        g_processed = 0;
    }
    pthread_mutex_unlock(&m_queue);
    pthread_mutex_unlock(&m_stats);
    return NULL;
}

static void *accounting(void *arg) {
    (void)arg;
    pthread_mutex_lock(&m_stats);
    g_processed += 0;
    pthread_mutex_unlock(&m_stats);
    return NULL;
}

int main(void) {
    pthread_t t1, t2, t3;
    pthread_create(&t1, NULL, consumer, NULL);
    pthread_create(&t2, NULL, rebalance, NULL);
    pthread_create(&t3, NULL, accounting, NULL);

    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    pthread_join(t3, NULL);
    return 0;
}
