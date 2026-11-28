#include <pthread.h>

static pthread_mutex_t m_files = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t m_cache = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t m_metrics = PTHREAD_MUTEX_INITIALIZER;
static int g_state = 0;

static void *flush_worker(void *arg) {
    (void)arg;
    pthread_mutex_lock(&m_files);
    pthread_mutex_lock(&m_cache);
    g_state++;
    pthread_mutex_unlock(&m_cache);
    pthread_mutex_unlock(&m_files);
    return NULL;
}

static void *metrics_worker(void *arg) {
    (void)arg;
    pthread_mutex_lock(&m_metrics);
    pthread_mutex_lock(&m_files);
    g_state += 2;
    pthread_mutex_unlock(&m_files);
    pthread_mutex_unlock(&m_metrics);
    return NULL;
}

static void *cache_worker(void *arg) {
    (void)arg;
    pthread_mutex_lock(&m_cache);
    pthread_mutex_lock(&m_metrics);
    g_state += 3;
    pthread_mutex_unlock(&m_metrics);
    pthread_mutex_unlock(&m_cache);
    return NULL;
}

int main(void) {
    pthread_t t1, t2, t3;
    pthread_create(&t1, NULL, flush_worker, NULL);
    pthread_create(&t2, NULL, metrics_worker, NULL);
    pthread_create(&t3, NULL, cache_worker, NULL);

    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    pthread_join(t3, NULL);
    return 0;
}
