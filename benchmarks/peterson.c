/**
 * Peterson's Mutual Exclusion Algorithm
 *
 * Classic 2-thread mutex using flags and turn variable.
 * Hard to relax — most ops need seq_cst under weak memory.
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

atomic_int flag0 = 0;
atomic_int flag1 = 0;
atomic_int turn = 0;
int shared_data = 0;

void *thread0(void *arg) {
    atomic_store_explicit(&flag0, 1, memory_order_seq_cst);
    atomic_store_explicit(&turn, 1, memory_order_seq_cst);
    for (__VERIFIER_loop_begin();;) {
        __VERIFIER_spin_start();
        if (!(atomic_load_explicit(&flag1, memory_order_seq_cst) &&
              atomic_load_explicit(&turn, memory_order_seq_cst) == 1))
            break;
        __VERIFIER_spin_end(0);
    }
    /* Critical section */
    shared_data++;
    atomic_store_explicit(&flag0, 0, memory_order_seq_cst);
    return NULL;
}

void *thread1(void *arg) {
    atomic_store_explicit(&flag1, 1, memory_order_seq_cst);
    atomic_store_explicit(&turn, 0, memory_order_seq_cst);
    for (__VERIFIER_loop_begin();;) {
        __VERIFIER_spin_start();
        if (!(atomic_load_explicit(&flag0, memory_order_seq_cst) &&
              atomic_load_explicit(&turn, memory_order_seq_cst) == 0))
            break;
        __VERIFIER_spin_end(0);
    }
    /* Critical section */
    shared_data++;
    atomic_store_explicit(&flag1, 0, memory_order_seq_cst);
    return NULL;
}

int main(void) {
    pthread_t t0, t1;
    pthread_create(&t0, NULL, thread0, NULL);
    pthread_create(&t1, NULL, thread1, NULL);
    pthread_join(t0, NULL);
    pthread_join(t1, NULL);
    assert(shared_data == 2);
    return 0;
}
