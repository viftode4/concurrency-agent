/**
 * Sequence Lock (SeqLock)
 *
 * Writer increments a sequence counter before and after updating data.
 * Reader retries if counter is odd or changed.
 *
 * Expected optimal orderings:
 *   - seq counter stores: release
 *   - seq counter loads: acquire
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

atomic_int seq = 0;
int data1 = 0;
int data2 = 0;

void *writer(void *arg) {
    /* Begin write: set seq to odd */
    int s = atomic_load_explicit(&seq, memory_order_seq_cst);
    atomic_store_explicit(&seq, s + 1, memory_order_seq_cst);
    data1 = 42;
    data2 = 84;
    /* End write: set seq to even */
    atomic_store_explicit(&seq, s + 2, memory_order_seq_cst);
    return NULL;
}

void *reader(void *arg) {
    int s1, s2, r1, r2;
    for (__VERIFIER_loop_begin();;) {
        __VERIFIER_spin_start();
        s1 = atomic_load_explicit(&seq, memory_order_seq_cst);
        if (s1 & 1) { __VERIFIER_spin_end(0); continue; }
        r1 = data1;
        r2 = data2;
        s2 = atomic_load_explicit(&seq, memory_order_seq_cst);
        if (s1 == s2) break;
        __VERIFIER_spin_end(0);
    }
    /* If we read the update, data must be consistent */
    if (s1 == 2) {
        assert(r1 == 42);
        assert(r2 == 84);
    }
    return NULL;
}

int main(void) {
    pthread_t tw, tr;
    pthread_create(&tw, NULL, writer, NULL);
    pthread_create(&tr, NULL, reader, NULL);
    pthread_join(tw, NULL);
    pthread_join(tr, NULL);
    return 0;
}
