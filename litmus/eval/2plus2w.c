/* 2+2W litmus test (two writes to two locations by two threads).
 *
 * Thread 1: x=1; y=2
 * Thread 2: y=1; x=2
 *
 * Under SC, the final state must have either x=2,y=2 or x=1,y=2 or x=2,y=1.
 * The outcome x=1,y=1 is impossible under SC (would require both threads'
 * second writes to be invisible). Under relaxed, x=1 && y=1 is reachable.
 *
 * Bug type: weak_memory (write-write reordering)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int x = 0;
atomic_int y = 0;

void *thread1(void *unused) {
    atomic_store_explicit(&x, 1, memory_order_relaxed);
    atomic_store_explicit(&y, 2, memory_order_relaxed);
    return NULL;
}

void *thread2(void *unused) {
    atomic_store_explicit(&y, 1, memory_order_relaxed);
    atomic_store_explicit(&x, 2, memory_order_relaxed);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, thread1, NULL);
    pthread_create(&t2, NULL, thread2, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    int fx = atomic_load_explicit(&x, memory_order_seq_cst);
    int fy = atomic_load_explicit(&y, memory_order_seq_cst);

    /* x=1 && y=1 means both second writes were "lost" — impossible under SC. */
    assert(!(fx == 1 && fy == 1));

    return 0;
}
