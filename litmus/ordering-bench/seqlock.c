/* Sequence Lock pattern.
 *
 * Writer increments seq# (odd = writing), writes data, increments seq# (even = done).
 * Reader spins until seq# is even, reads data, checks seq# hasn't changed.
 * Data variables are atomic with relaxed ordering to avoid GenMC non-atomic race reports.
 *
 * Minimum safe orderings:
 *   seq store (begin write): release
 *   data stores:             relaxed (ordered by surrounding seq release/acquire)
 *   seq store (end write):   release (publishes data)
 *   seq load (reader spin):  acquire (sees published data)
 *   data loads (reader):     relaxed (ordered by surrounding seq acquire)
 *   seq load (reader check): acquire
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int seq = 0;
atomic_int data1 = 0;
atomic_int data2 = 0;

/* OP1: seq store begin (line 27) -- current: seq_cst, min: release */
/* OP2: seq store end   (line 30) -- current: seq_cst, min: release */
void *writer(void *unused) {
    atomic_store_explicit(&seq, 1, memory_order_seq_cst);    /* OP1: begin write (odd) */
    atomic_store_explicit(&data1, 10, memory_order_relaxed);
    atomic_store_explicit(&data2, 20, memory_order_relaxed);
    atomic_store_explicit(&seq, 2, memory_order_seq_cst);    /* OP2: end write (even) */
    return NULL;
}

/* OP3: seq load (spin)  (line 36) -- current: seq_cst, min: acquire */
/* OP4: seq load (check) (line 41) -- current: seq_cst, min: acquire */
void *reader(void *unused) {
    int s1, s2;
    do {
        s1 = atomic_load_explicit(&seq, memory_order_seq_cst);  /* OP3 */
    } while (s1 & 1);  /* spin while odd (writer in progress) */

    int d1 = atomic_load_explicit(&data1, memory_order_relaxed);
    int d2 = atomic_load_explicit(&data2, memory_order_relaxed);

    s2 = atomic_load_explicit(&seq, memory_order_seq_cst);  /* OP4 */

    if (s1 == s2 && s1 == 2) {
        /* Consistent read after write: data must match what writer wrote */
        assert(d1 == 10 && d2 == 20);
    }
    return NULL;
}

int main() {
    pthread_t tw, tr;
    pthread_create(&tw, NULL, writer, NULL);
    pthread_create(&tr, NULL, reader, NULL);
    pthread_join(tw, NULL);
    pthread_join(tr, NULL);

    return 0;
}
