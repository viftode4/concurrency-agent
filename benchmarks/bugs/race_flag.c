/**
 * race_flag.c — Flag-based synchronization without memory barriers.
 * Bug: Thread B reads shared data before Thread A has finished writing it,
 *      despite a flag variable intended to signal completion.
 * Known bug type: data_race
 */
#include <pthread.h>
#include <stdio.h>

int data = 0;
int flag = 0;

void *writer(void *arg) {
    data = 42;   // Write shared data
    flag = 1;    // Signal that data is ready (no barrier!)
    return NULL;
}

void *reader(void *arg) {
    while (flag == 0) {
        // Busy-wait for flag (DATA RACE: flag read without sync)
    }
    // DATA RACE: may read stale value of data
    if (data != 42) {
        printf("BUG: data = %d, expected 42\n", data);
    } else {
        printf("OK: data = %d\n", data);
    }
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t2, NULL, reader, NULL);
    pthread_create(&t1, NULL, writer, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    return 0;
}
