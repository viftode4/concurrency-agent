/* Hand-off pattern (simplified reference counting).
 *
 * Thread 1 writes data and sets a "done" flag with release.
 * Thread 2 spins on the flag with acquire, then reads data.
 * This is equivalent to the release-acquire pair in reference counting
 * where the last decrementer needs to see all prior writes.
 *
 * Unlike the flag_sync benchmark, this uses fetch_sub (RMW) as the
 * release operation, matching real refcount patterns.
 *
 * Minimum safe orderings:
 *   data store:   relaxed (ordered by flag release)
 *   fetch_sub:    release (publishes data write)
 *   flag load:    acquire (sees published data)
 *   data load:    relaxed (ordered by flag acquire)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int data = 0;
atomic_int countdown = 1;  /* starts at 1; T1 decrements to 0 */
int result = -1;

/* OP1: data store  (line 28) -- current: seq_cst, min: relaxed */
/* OP2: fetch_sub   (line 29) -- current: seq_cst, min: release */
void *producer(void *unused) {
    atomic_store_explicit(&data, 42, memory_order_seq_cst);           /* OP1 */
    atomic_fetch_sub_explicit(&countdown, 1, memory_order_seq_cst);   /* OP2 */
    return NULL;
}

/* OP3: countdown load (line 35) -- current: seq_cst, min: acquire */
/* OP4: data load      (line 37) -- current: seq_cst, min: relaxed */
void *consumer(void *unused) {
    while (atomic_load_explicit(&countdown, memory_order_seq_cst) != 0)  /* OP3 */
        ;
    result = atomic_load_explicit(&data, memory_order_seq_cst);         /* OP4 */
    assert(result == 42);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, producer, NULL);
    pthread_create(&t2, NULL, consumer, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    return 0;
}
