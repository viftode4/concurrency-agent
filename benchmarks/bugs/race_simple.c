/**
 * race_simple.c — Simple data race on a shared counter.
 * Bug: Two threads increment a shared variable without synchronization.
 * Known bug type: data_race
 */
#include <pthread.h>
#include <stdio.h>

int counter = 0;

void *increment(void *arg) {
    for (int i = 0; i < 100000; i++) {
        counter++;  // DATA RACE: unsynchronized read-modify-write
    }
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, increment, NULL);
    pthread_create(&t2, NULL, increment, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    printf("Counter: %d (expected 200000)\n", counter);
    return 0;
}
