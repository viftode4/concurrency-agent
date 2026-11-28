#include <pthread.h>
#include <string.h>

#define CAP 12
#define P 2
#define C 2
#define ITEMS 1200

static int q[CAP];
static int head = 0;
static int tail = 0;
static int count = 0;
static pthread_mutex_t q_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t not_empty = PTHREAD_COND_INITIALIZER;
static pthread_cond_t not_full = PTHREAD_COND_INITIALIZER;

static void queue_push(int v) {
    pthread_mutex_lock(&q_lock);
    while (count == CAP) {
        pthread_cond_wait(&not_full, &q_lock);
    }
    q[tail] = v;
    tail = (tail + 1) % CAP;
    count++;
    pthread_cond_signal(&not_empty);
    pthread_mutex_unlock(&q_lock);
}

static int queue_pop(void) {
    pthread_mutex_lock(&q_lock);
    while (count == 0) {
        pthread_cond_wait(&not_empty, &q_lock);
    }
    int v = q[head];
    head = (head + 1) % CAP;
    count--;
    pthread_cond_signal(&not_full);
    pthread_mutex_unlock(&q_lock);
    return v;
}

static void *producer(void *arg) {
    int id = (int)(long)arg;
    for (int i = 0; i < ITEMS; i++) {
        queue_push(id * 100000 + i);
    }
    return NULL;
}

static void *consumer(void *arg) {
    (void)arg;
    long sink = 0;
    for (int i = 0; i < ITEMS; i++) {
        sink += queue_pop();
    }
    (void)sink;
    return NULL;
}

int main(void) {
    pthread_t tp[P], tc[C];
    memset(q, 0, sizeof(q));

    for (int i = 0; i < P; i++) {
        pthread_create(&tp[i], NULL, producer, (void *)(long)i);
    }
    for (int i = 0; i < C; i++) {
        pthread_create(&tc[i], NULL, consumer, NULL);
    }
    for (int i = 0; i < P; i++) {
        pthread_join(tp[i], NULL);
    }
    for (int i = 0; i < C; i++) {
        pthread_join(tc[i], NULL);
    }
    return 0;
}
