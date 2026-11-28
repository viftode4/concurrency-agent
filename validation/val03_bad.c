#include <pthread.h>
#include <stdlib.h>
#include <string.h>

#define SLOTS    16
#define WRITERS  3
#define READERS  3
#define OPS      200

static int ring[SLOTS];
static volatile int head = 0;
static volatile int tail = 0;

void *writer(void *arg) {
    int id = (int)(long)arg;
    for (int i = 0; i < OPS; i++) {
        int h = head;
        int next = (h + 1) % SLOTS;
        if (next != tail) {
            ring[h] = id * 1000 + i;
            head = next;
        }
    }
    return NULL;
}

void *reader(void *arg) {
    int sum = 0;
    for (int i = 0; i < OPS; i++) {
        int t = tail;
        if (t != head) {
            sum += ring[t];
            tail = (t + 1) % SLOTS;
        }
    }
    (void)sum;
    return NULL;
}

int main(void) {
    pthread_t w[WRITERS], r[READERS];
    memset(ring, 0, sizeof(ring));

    for (int i = 0; i < WRITERS; i++)
        pthread_create(&w[i], NULL, writer, (void *)(long)i);
    for (int i = 0; i < READERS; i++)
        pthread_create(&r[i], NULL, reader, (void *)(long)i);

    for (int i = 0; i < WRITERS; i++)
        pthread_join(w[i], NULL);
    for (int i = 0; i < READERS; i++)
        pthread_join(r[i], NULL);

    return 0;
}
