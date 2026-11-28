/**
 * Simple Flag-based Producer-Consumer
 *
 * One producer writes data then sets a flag.
 * One consumer waits on the flag then reads data.
 *
 * Expected optimal orderings:
 *   - flag store: release
 *   - flag load: acquire
 *   - data store/load can be plain (protected by flag)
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

int data = 0;
atomic_int flag = 0;

void *producer(void *arg) {
    data = 42;
    atomic_store_explicit(&flag, 1, memory_order_seq_cst);
    return NULL;
}

void *consumer(void *arg) {
    for (__VERIFIER_loop_begin();;) {
        __VERIFIER_spin_start();
        if (atomic_load_explicit(&flag, memory_order_seq_cst) == 1)
            break;
        __VERIFIER_spin_end(0);
    }
    assert(data == 42);
    return NULL;
}

int main(void) {
    pthread_t tp, tc;
    pthread_create(&tp, NULL, producer, NULL);
    pthread_create(&tc, NULL, consumer, NULL);
    pthread_join(tp, NULL);
    pthread_join(tc, NULL);
    return 0;
}
