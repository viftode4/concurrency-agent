#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

struct req {
    uint32_t id;
    uint32_t sz;
    uint8_t data[64];
};

struct ctx {
    struct req* items;
    size_t cap;
    size_t count;
    uint64_t bytes;
    pthread_mutex_t m;
};

void init_ctx(struct ctx* c, size_t cap) {
    c->items = calloc(cap, sizeof(struct req));
    c->cap = cap;
    c->count = 0;
    c->bytes = 0;
    pthread_mutex_init(&c->m, NULL);
}

void process_data(struct req* r) {
    for (int i = 0; i < 64; i++) {
        r->data[i] = (uint8_t)(r->id ^ i);
    }
}

void* worker(void* arg) {
    struct ctx* c = arg;
    for (int i = 0; i < 20000; i++) {
        struct req local;
        local.id = i;
        local.sz = 64;
        process_data(&local);

        pthread_mutex_lock(&c->m);
        size_t idx = c->count;
        if (idx < c->cap) {
            c->count++;
        } else {
            idx = c->cap - 1;
        }
        pthread_mutex_unlock(&c->m);

        memcpy(&c->items[idx], &local, sizeof(struct req));

        pthread_mutex_lock(&c->m);
        c->bytes += local.sz;
        pthread_mutex_unlock(&c->m);
    }
    return NULL;
}

int main(void) {
    struct ctx c;
    init_ctx(&c, 100000);

    pthread_t t[6];
    for (int i = 0; i < 6; i++) {
        pthread_create(&t[i], NULL, worker, &c);
    }

    for (int i = 0; i < 6; i++) {
        pthread_join(t[i], NULL);
    }

    free(c.items);
    return 0;
}
