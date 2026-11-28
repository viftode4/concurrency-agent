#include <pthread.h>
#include <stdlib.h>
#include <stdint.h>

#define Q_CAP 256

struct data {
    uint32_t a;
    uint32_t b;
};

struct store {
    struct data buf[Q_CAP];
    int h;
    int t;
    int cnt;
    int done;
    pthread_mutex_t m;
    pthread_cond_t c_p;
    pthread_cond_t c_c;
};

void* p_func(void* arg) {
    struct store* s = arg;
    for (int i = 0; i < 50000; i++) {
        struct data d;
        d.a = i;
        d.b = i * 2;

        pthread_mutex_lock(&s->m);
        while (s->cnt == Q_CAP) {
            pthread_cond_wait(&s->c_p, &s->m);
        }
        s->buf[s->t] = d;
        s->t = (s->t + 1) % Q_CAP;
        s->cnt++;
        pthread_cond_signal(&s->c_c);
        pthread_mutex_unlock(&s->m);
    }
    return NULL;
}

void* c_func(void* arg) {
    struct store* s = arg;
    while (1) {
        pthread_mutex_lock(&s->m);
        while (s->cnt == 0 && !s->done) {
            pthread_cond_wait(&s->c_c, &s->m);
        }
        if (s->cnt == 0 && s->done) {
            pthread_mutex_unlock(&s->m);
            break;
        }
        struct data d = s->buf[s->h];
        s->h = (s->h + 1) % Q_CAP;
        s->cnt--;
        pthread_cond_signal(&s->c_p);
        pthread_mutex_unlock(&s->m);

        volatile uint32_t dummy = d.a + d.b;
        (void)dummy;
    }
    return NULL;
}

int main(void) {
    struct store s;
    s.h = 0;
    s.t = 0;
    s.cnt = 0;
    s.done = 0;
    pthread_mutex_init(&s.m, NULL);
    pthread_cond_init(&s.c_p, NULL);
    pthread_cond_init(&s.c_c, NULL);

    pthread_t pt[3];
    pthread_t ct[3];

    for (int i = 0; i < 3; i++) {
        pthread_create(&pt[i], NULL, p_func, &s);
        pthread_create(&ct[i], NULL, c_func, &s);
    }

    for (int i = 0; i < 3; i++) {
        pthread_join(pt[i], NULL);
    }

    pthread_mutex_lock(&s.m);
    s.done = 1;
    pthread_cond_broadcast(&s.c_c);
    pthread_mutex_unlock(&s.m);

    for (int i = 0; i < 3; i++) {
        pthread_join(ct[i], NULL);
    }

    return 0;
}
