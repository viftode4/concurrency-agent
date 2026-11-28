#include <pthread.h>
#include <stdlib.h>

struct job {
    int id;
    int payload[128];
    struct job* next;
};

struct q {
    struct job* head;
    struct job* tail;
    int ready;
    int terminate;
    pthread_mutex_t m;
    pthread_cond_t cv;
};

void* worker(void* arg) {
    struct q* wq = arg;

    volatile int dummy = 0;
    for (int i = 0; i < 10000000; i++) {
        dummy += (i * 3) % 7;
    }

    while (1) {
        pthread_mutex_lock(&wq->m);
        if (!wq->ready) {
            pthread_cond_wait(&wq->cv, &wq->m);
        }

        struct job* j = wq->head;
        if (j) {
            wq->head = j->next;
            if (!wq->head) wq->tail = NULL;
        } else if (wq->terminate) {
            pthread_mutex_unlock(&wq->m);
            break;
        }
        pthread_mutex_unlock(&wq->m);

        if (j) {
            free(j);
        }
    }
    return NULL;
}

int main(void) {
    struct q wq;
    wq.head = NULL;
    wq.tail = NULL;
    wq.ready = 0;
    wq.terminate = 0;
    pthread_mutex_init(&wq.m, NULL);
    pthread_cond_init(&wq.cv, NULL);

    pthread_t t[4];
    for (int i = 0; i < 4; i++) {
        pthread_create(&t[i], NULL, worker, &wq);
    }

    for (int i = 0; i < 500; i++) {
        struct job* n = malloc(sizeof(struct job));
        n->id = i;
        n->next = NULL;

        pthread_mutex_lock(&wq.m);
        if (wq.tail) {
            wq.tail->next = n;
            wq.tail = n;
        } else {
            wq.head = n;
            wq.tail = n;
        }
        pthread_mutex_unlock(&wq.m);
    }

    pthread_mutex_lock(&wq.m);
    wq.ready = 1;
    wq.terminate = 1;
    pthread_cond_broadcast(&wq.cv);
    pthread_mutex_unlock(&wq.m);

    for (int i = 0; i < 4; i++) {
        pthread_join(t[i], NULL);
    }

    return 0;
}
