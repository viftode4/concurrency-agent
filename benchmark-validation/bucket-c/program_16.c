#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

struct block {
    int val[512];
    uint32_t checksum;
};

struct sys {
    struct block b1;
    struct block b2;
    uint32_t state;
    pthread_mutex_t m_b1;
    pthread_mutex_t m_b2;
    pthread_mutex_t m_st;
};

void upd_block(struct block* b, int factor) {
    b->checksum = 0;
    for (int i = 0; i < 512; i++) {
        b->val[i] ^= factor;
        b->checksum += (uint32_t)b->val[i];
    }
}

void* task_a(void* arg) {
    struct sys* s = arg;
    for (int i = 0; i < 20000; i++) {
        pthread_mutex_lock(&s->m_st);
        s->state++;
        if (s->state % 8 == 0) {
            pthread_mutex_lock(&s->m_b1);
            upd_block(&s->b1, i);
            pthread_mutex_unlock(&s->m_b1);
        }
        pthread_mutex_unlock(&s->m_st);
    }
    return NULL;
}

void* task_b(void* arg) {
    struct sys* s = arg;
    for (int i = 0; i < 20000; i++) {
        pthread_mutex_lock(&s->m_b1);
        upd_block(&s->b1, i * 2);
        if (s->b1.checksum % 16 == 0) {
            pthread_mutex_lock(&s->m_b2);
            upd_block(&s->b2, i);
            pthread_mutex_unlock(&s->m_b2);
        }
        pthread_mutex_unlock(&s->m_b1);
    }
    return NULL;
}

void* task_c(void* arg) {
    struct sys* s = arg;
    for (int i = 0; i < 20000; i++) {
        pthread_mutex_lock(&s->m_b2);
        upd_block(&s->b2, i * 3);
        if (s->b2.checksum % 4 == 0) {
            pthread_mutex_lock(&s->m_st);
            s->state ^= s->b2.checksum;
            pthread_mutex_unlock(&s->m_st);
        }
        pthread_mutex_unlock(&s->m_b2);
    }
    return NULL;
}

int main(void) {
    struct sys s;
    memset(&s, 0, sizeof(s));
    pthread_mutex_init(&s.m_b1, NULL);
    pthread_mutex_init(&s.m_b2, NULL);
    pthread_mutex_init(&s.m_st, NULL);

    pthread_t t1, t2, t3;
    pthread_create(&t1, NULL, task_a, &s);
    pthread_create(&t2, NULL, task_b, &s);
    pthread_create(&t3, NULL, task_c, &s);

    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    pthread_join(t3, NULL);

    return 0;
}