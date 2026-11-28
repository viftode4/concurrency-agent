/**
 * order_violation.c — Thread execution order assumption violation.
 * Bug: Thread B assumes Thread A has already initialized a resource,
 *      but there's no synchronization to guarantee ordering.
 * Known bug type: order_violation
 */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int *buffer;
    int size;
} SharedState;

SharedState state = {NULL, 0};

void *initializer(void *arg) {
    // Simulate some work before initialization
    state.buffer = (int *)malloc(10 * sizeof(int));
    state.size = 10;
    for (int i = 0; i < 10; i++) {
        state.buffer[i] = i * i;
    }
    return NULL;
}

void *consumer(void *arg) {
    // ORDER VIOLATION: assumes initializer has run first
    // No synchronization to guarantee state.buffer is non-NULL
    int sum = 0;
    for (int i = 0; i < state.size; i++) {
        sum += state.buffer[i];  // May crash if buffer is NULL
    }
    printf("Sum: %d\n", sum);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    // Both threads start concurrently — no ordering guarantee
    pthread_create(&t1, NULL, initializer, NULL);
    pthread_create(&t2, NULL, consumer, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    if (state.buffer) free(state.buffer);
    return 0;
}
