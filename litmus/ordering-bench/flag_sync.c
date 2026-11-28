/* Flag-based synchronization between two threads.
 *
 * Thread 1 produces data, sets flag. Thread 2 spins on flag, reads data.
 * Classic acquire/release pattern. seq_cst is overstrong.
 *
 * Minimum safe orderings:
 *   data store:  relaxed  (ordered by flag release)
 *   flag store:  release  (publishes data)
 *   flag load:   acquire  (sees published data)
 *   data load:   relaxed  (ordered by flag acquire)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

int payload = 0;
atomic_int ready = 0;
int observed = -1;

/* OP1: ready store (line 24) -- current: seq_cst, min: release */
void *producer(void *unused) {
    payload = 42;
    atomic_store_explicit(&ready, 1, memory_order_seq_cst);  /* OP1 */
    return NULL;
}

/* OP2: ready load (line 31) -- current: seq_cst, min: acquire */
void *consumer(void *unused) {
    while (atomic_load_explicit(&ready, memory_order_seq_cst) == 0)  /* OP2 */
        ;  /* spin */
    observed = payload;
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, producer, NULL);
    pthread_create(&t2, NULL, consumer, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    assert(observed == 42);

    return 0;
}
