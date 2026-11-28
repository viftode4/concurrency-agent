/**
 * atomicity_violation.c — Check-then-act pattern without atomicity.
 * Bug: Thread checks a condition and acts on it, but another thread
 *      modifies the shared state between the check and the act.
 * Known bug type: atomicity_violation
 */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>

int *shared_ptr = NULL;
pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

void *init_thread(void *arg) {
    pthread_mutex_lock(&lock);
    if (shared_ptr == NULL) {
        shared_ptr = (int *)malloc(sizeof(int));
        *shared_ptr = 42;
    }
    pthread_mutex_unlock(&lock);
    return NULL;
}

void *use_thread(void *arg) {
    // ATOMICITY VIOLATION: check and use are not atomic
    if (shared_ptr != NULL) {
        // Another thread could free shared_ptr between check and use
        printf("Value: %d\n", *shared_ptr);
    }
    return NULL;
}

void *free_thread(void *arg) {
    pthread_mutex_lock(&lock);
    if (shared_ptr != NULL) {
        free(shared_ptr);
        shared_ptr = NULL;  // Another thread may have read the old pointer
    }
    pthread_mutex_unlock(&lock);
    return NULL;
}

int main() {
    pthread_t t1, t2, t3;
    pthread_create(&t1, NULL, init_thread, NULL);
    pthread_join(t1, NULL);

    pthread_create(&t2, NULL, use_thread, NULL);
    pthread_create(&t3, NULL, free_thread, NULL);
    pthread_join(t2, NULL);
    pthread_join(t3, NULL);
    return 0;
}
