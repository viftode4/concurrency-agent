/**
 * deadlock_simple.c — Classic ABBA deadlock.
 * Bug: Two threads acquire two mutexes in opposite order.
 * Known bug type: deadlock
 */
#include <pthread.h>
#include <stdio.h>

pthread_mutex_t lock_a = PTHREAD_MUTEX_INITIALIZER;
pthread_mutex_t lock_b = PTHREAD_MUTEX_INITIALIZER;
int resource_a = 0;
int resource_b = 0;

void *thread_ab(void *arg) {
    pthread_mutex_lock(&lock_a);
    // DEADLOCK: if thread_ba holds lock_b and waits for lock_a
    resource_a++;
    pthread_mutex_lock(&lock_b);
    resource_b++;
    pthread_mutex_unlock(&lock_b);
    pthread_mutex_unlock(&lock_a);
    return NULL;
}

void *thread_ba(void *arg) {
    pthread_mutex_lock(&lock_b);
    // DEADLOCK: if thread_ab holds lock_a and waits for lock_b
    resource_b++;
    pthread_mutex_lock(&lock_a);
    resource_a++;
    pthread_mutex_unlock(&lock_a);
    pthread_mutex_unlock(&lock_b);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, thread_ab, NULL);
    pthread_create(&t2, NULL, thread_ba, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    printf("Done: a=%d, b=%d\n", resource_a, resource_b);
    return 0;
}
