#include <pthread.h>
#include <assert.h>
#include <stdlib.h>
#include <unistd.h>

typedef struct {
    int ready;
    int *ptr;
} shared_t;

static shared_t g = {0, 0};
static pthread_mutex_t ready_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t data_lock = PTHREAD_MUTEX_INITIALIZER;

static void *publisher(void *arg) {
    (void)arg;
    int *buf = (int *)malloc(sizeof(int));
    *buf = 42;

    pthread_mutex_lock(&ready_lock);
    g.ready = 1;
    pthread_mutex_unlock(&ready_lock);

    usleep(1500);

    pthread_mutex_lock(&data_lock);
    g.ptr = buf;
    pthread_mutex_unlock(&data_lock);
    return NULL;
}

static void *consumer(void *arg) {
    (void)arg;
    while (1) {
        pthread_mutex_lock(&ready_lock);
        int r = g.ready;
        pthread_mutex_unlock(&ready_lock);
        if (r) {
            break;
        }
        usleep(100);
    }

    pthread_mutex_lock(&data_lock);
    int *p = g.ptr;
    pthread_mutex_unlock(&data_lock);

    assert(p != NULL);
    return NULL;
}

int main(void) {
    pthread_t a, b;
    pthread_create(&a, NULL, consumer, NULL);
    pthread_create(&b, NULL, publisher, NULL);
    pthread_join(a, NULL);
    pthread_join(b, NULL);
    return 0;
}
