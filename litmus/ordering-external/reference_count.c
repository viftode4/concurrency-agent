/**
 * Reference Counting
 *
 * Thread-safe reference counter pattern.
 *
 * Expected optimal orderings:
 *   - ref_inc (fetch_add): relaxed
 *   - ref_dec (fetch_sub): acq_rel (need acquire to see prior writes on last dec)
 *   - freed store: relaxed (or release)
 */

#include <pthread.h>
#include <assert.h>
#include <stdatomic.h>

atomic_int refcount = 2; /* one per thread */
int data = 42;
atomic_int freed = 0;

void obj_unref(void) {
    int old = atomic_fetch_sub_explicit(&refcount, 1, memory_order_seq_cst);
    if (old == 1) {
        /* Last reference — "free" the object */
        atomic_store_explicit(&freed, 1, memory_order_seq_cst);
    }
}

void *worker(void *arg) {
    /* Use the object */
    int val = data;
    assert(val == 42);
    /* Release reference */
    obj_unref();
    return NULL;
}

int main(void) {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, worker, NULL);
    pthread_create(&t2, NULL, worker, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    assert(atomic_load(&freed) == 1);
    return 0;
}
