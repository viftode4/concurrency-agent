#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define TBL_SZ 1024

struct entry {
    uint32_t k;
    uint32_t v;
    uint32_t flg;
};

struct db {
    struct entry e[TBL_SZ];
    pthread_rwlock_t rw;
};

void* r_proc(void* arg) {
    struct db* d = arg;
    uint32_t acc = 0;

    for (int i = 0; i < 40000; i++) {
        pthread_rwlock_rdlock(&d->rw);
        for (int j = 0; j < TBL_SZ; j++) {
            if (d->e[j].flg == 1) {
                acc += d->e[j].v;
            }
        }
        pthread_rwlock_unlock(&d->rw);
    }

    volatile uint32_t dummy = acc;
    (void)dummy;
    return NULL;
}

void* w_proc(void* arg) {
    struct db* d = arg;
    for (int i = 0; i < 5000; i++) {
        pthread_rwlock_wrlock(&d->rw);
        for (int j = 0; j < 10; j++) {
            int idx = (i + j) % TBL_SZ;
            d->e[idx].k = i;
            d->e[idx].v = i * j;
            d->e[idx].flg = 1;
        }
        pthread_rwlock_unlock(&d->rw);
    }
    return NULL;
}

int main(void) {
    struct db* d = malloc(sizeof(struct db));
    memset(d->e, 0, sizeof(d->e));
    pthread_rwlock_init(&d->rw, NULL);

    pthread_t r[4];
    pthread_t w[2];

    for (int i = 0; i < 4; i++) {
        pthread_create(&r[i], NULL, r_proc, d);
    }
    for (int i = 0; i < 2; i++) {
        pthread_create(&w[i], NULL, w_proc, d);
    }

    for (int i = 0; i < 4; i++) {
        pthread_join(r[i], NULL);
    }
    for (int i = 0; i < 2; i++) {
        pthread_join(w[i], NULL);
    }

    pthread_rwlock_destroy(&d->rw);
    free(d);
    return 0;
}
