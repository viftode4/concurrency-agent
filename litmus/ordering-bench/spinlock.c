/* Spinlock via atomic exchange.
 *
 * Lock: exchange(1, acquire) -- spins until it gets 0 back.
 * Unlock: store(0, release).
 * Critical section writes are protected by the acq/rel pair.
 * Assertions are INSIDE threads to ensure atomic orderings
 * (not pthread_join) provide the happens-before.
 *
 * Minimum safe orderings:
 *   exchange (lock):   acquire  (sees prior unlock's release)
 *   store (unlock):    release  (publishes critical section writes)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int lock_var = 0;
int shared_val = 0;

/* OP1: exchange (line 23) -- current: seq_cst, min: acquire */
void spin_lock(void) {
    while (atomic_exchange_explicit(&lock_var, 1, memory_order_seq_cst) != 0)  /* OP1 */
        ;  /* spin */
}

/* OP2: store (line 29) -- current: seq_cst, min: release */
void spin_unlock(void) {
    atomic_store_explicit(&lock_var, 0, memory_order_seq_cst);  /* OP2 */
}

void *writer(void *unused) {
    spin_lock();
    shared_val = 42;
    spin_unlock();
    return NULL;
}

void *reader(void *unused) {
    spin_lock();
    /* Must see writer's store -- depends on acquire/release of spinlock */
    int val = shared_val;
    spin_unlock();
    assert(val == 0 || val == 42);  /* must be one or the other, never torn */
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, writer, NULL);
    pthread_create(&t2, NULL, reader, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    return 0;
}
