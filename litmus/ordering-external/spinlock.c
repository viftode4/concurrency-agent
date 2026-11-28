/**
 * Simple TAS Spinlock (model-checker-friendly)
 *
 * Uses __VERIFIER_loop_begin / __VERIFIER_spin_start / __VERIFIER_spin_end
 * annotations for GenMC to handle the spin loop.
 *
 * Expected optimal orderings:
 *   - lock exchange: acquire
 *   - unlock store: release
 */

#include <pthread.h>
#include <assert.h>
#include <stdatomic.h>

#ifdef VSYNC_VERIFICATION_GENMC
#include <genmc.h>
#else
#define __VERIFIER_loop_begin()
#define __VERIFIER_spin_start()
#define __VERIFIER_spin_end(c) (c)
#endif

atomic_int lock_var = 0;
int shared_data = 0;

void spin_lock(void) {
    for (__VERIFIER_loop_begin();;) {
        __VERIFIER_spin_start();
        int expected = 0;
        if (atomic_compare_exchange_strong_explicit(&lock_var, &expected, 1,
                memory_order_seq_cst, memory_order_seq_cst)) {
            break;
        }
        __VERIFIER_spin_end(0);
    }
}

void spin_unlock(void) {
    atomic_store_explicit(&lock_var, 0, memory_order_seq_cst);
}

void *worker(void *arg) {
    spin_lock();
    shared_data++;
    spin_unlock();
    return NULL;
}

int main(void) {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, worker, NULL);
    pthread_create(&t2, NULL, worker, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    assert(shared_data == 2);
    return 0;
}
