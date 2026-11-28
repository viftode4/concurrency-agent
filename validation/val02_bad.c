#include <pthread.h>

pthread_mutex_t m1 = PTHREAD_MUTEX_INITIALIZER;
pthread_mutex_t m2 = PTHREAD_MUTEX_INITIALIZER;
static int g_state = 0;

void *fn_a(void *arg) {
    pthread_mutex_lock(&m1);
    pthread_mutex_lock(&m2);
    g_state += 1;
    pthread_mutex_unlock(&m2);
    pthread_mutex_unlock(&m1);
    return NULL;
}

void *fn_b(void *arg) {
    pthread_mutex_lock(&m2);
    pthread_mutex_lock(&m1);
    g_state -= 1;
    pthread_mutex_unlock(&m1);
    pthread_mutex_unlock(&m2);
    return NULL;
}

int main(void) {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, fn_a, NULL);
    pthread_create(&t2, NULL, fn_b, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    return 0;
}
