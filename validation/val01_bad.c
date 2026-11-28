#include <pthread.h>
#include <stdlib.h>

static int g_val = 0;

void *fn_a(void *arg) {
    for (int i = 0; i < 1000; i++)
        g_val++;
    return NULL;
}

void *fn_b(void *arg) {
    for (int i = 0; i < 1000; i++)
        g_val--;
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
