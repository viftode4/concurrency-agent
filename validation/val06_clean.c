#include <pthread.h>
#include <stdlib.h>
#include <string.h>

#define CAPACITY 8
#define PRODUCERS 2
#define CONSUMERS 2
#define ITEMS_PER 10

static int buffer[CAPACITY];
static int buf_count = 0;
static int buf_in = 0;
static int buf_out = 0;

pthread_mutex_t mtx = PTHREAD_MUTEX_INITIALIZER;
pthread_cond_t not_full = PTHREAD_COND_INITIALIZER;
pthread_cond_t not_empty = PTHREAD_COND_INITIALIZER;

void *producer(void *arg) {
    int id = (int)(long)arg;
    for (int i = 0; i < ITEMS_PER; i++) {
        pthread_mutex_lock(&mtx);
        while (buf_count == CAPACITY)
            pthread_cond_wait(&not_full, &mtx);

        buffer[buf_in] = id * 100 + i;
        buf_in = (buf_in + 1) % CAPACITY;
        buf_count++;

        pthread_cond_signal(&not_empty);
        pthread_mutex_unlock(&mtx);
    }
    return NULL;
}

void *consumer(void *arg) {
    for (int i = 0; i < ITEMS_PER; i++) {
        pthread_mutex_lock(&mtx);
        while (buf_count == 0)
            pthread_cond_wait(&not_empty, &mtx);

        int val = buffer[buf_out];
        buf_out = (buf_out + 1) % CAPACITY;
        buf_count--;
        (void)val;

        pthread_cond_signal(&not_full);
        pthread_mutex_unlock(&mtx);
    }
    return NULL;
}

int main(void) {
    pthread_t prod[PRODUCERS], cons[CONSUMERS];
    memset(buffer, 0, sizeof(buffer));

    for (int i = 0; i < PRODUCERS; i++)
        pthread_create(&prod[i], NULL, producer, (void *)(long)i);
    for (int i = 0; i < CONSUMERS; i++)
        pthread_create(&cons[i], NULL, consumer, (void *)(long)i);

    for (int i = 0; i < PRODUCERS; i++)
        pthread_join(prod[i], NULL);
    for (int i = 0; i < CONSUMERS; i++)
        pthread_join(cons[i], NULL);

    return 0;
}
