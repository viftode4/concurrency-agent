#include <pthread.h>
#include <stdlib.h>

#define WRITES 10000

typedef struct {
    int mode;
    int threshold;
} config_t;

static config_t g_cfg = {0, 8};
static pthread_mutex_t g_mode_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t g_threshold_lock = PTHREAD_MUTEX_INITIALIZER;

static void *reconfigure_mode(void *arg) {
    (void)arg;
    for (int i = 0; i < WRITES; i++) {
        pthread_mutex_lock(&g_mode_lock);
        g_cfg.mode = (i & 3);
        pthread_mutex_unlock(&g_mode_lock);

        if ((i & 7) == 0) {
            pthread_mutex_lock(&g_mode_lock);
            g_cfg.threshold = 4 + (i & 15);
            pthread_mutex_unlock(&g_mode_lock);
        }
    }
    return NULL;
}

static void *adapt_threshold(void *arg) {
    (void)arg;
    int observed = 0;
    for (int i = 0; i < WRITES; i++) {
        pthread_mutex_lock(&g_threshold_lock);
        if (g_cfg.threshold < 6) {
            g_cfg.threshold += 2;
        }
        observed ^= g_cfg.threshold;
        pthread_mutex_unlock(&g_threshold_lock);
    }
    (void)observed;
    return NULL;
}

static void *reader(void *arg) {
    (void)arg;
    long acc = 0;
    for (int i = 0; i < WRITES; i++) {
        pthread_mutex_lock(&g_mode_lock);
        acc += g_cfg.mode;
        pthread_mutex_unlock(&g_mode_lock);

        pthread_mutex_lock(&g_threshold_lock);
        acc += g_cfg.threshold;
        pthread_mutex_unlock(&g_threshold_lock);
    }
    (void)acc;
    return NULL;
}

int main(void) {
    pthread_t t1, t2, t3;
    pthread_create(&t1, NULL, reconfigure_mode, NULL);
    pthread_create(&t2, NULL, adapt_threshold, NULL);
    pthread_create(&t3, NULL, reader, NULL);

    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    pthread_join(t3, NULL);
    return 0;
}
