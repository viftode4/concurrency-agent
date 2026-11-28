/* Independent Reads of Independent Writes (IRIW) litmus test.
 *
 * Two writers independently write to x and y.
 * Two readers observe both writes but in different orders.
 * Under seq_cst: impossible. Under relaxed: both orderings are observable.
 *
 * Bug type: weak_memory (IRIW)
 * Expected: GenMC with relaxed atomics should find the weak outcome.
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int x = 0;
atomic_int y = 0;
int r1, r2, r3, r4;

void *writer_x(void *unused) {
    atomic_store_explicit(&x, 1, memory_order_relaxed);
    return NULL;
}

void *writer_y(void *unused) {
    atomic_store_explicit(&y, 1, memory_order_relaxed);
    return NULL;
}

void *reader1(void *unused) {
    r1 = atomic_load_explicit(&x, memory_order_relaxed);
    r2 = atomic_load_explicit(&y, memory_order_relaxed);
    return NULL;
}

void *reader2(void *unused) {
    r3 = atomic_load_explicit(&y, memory_order_relaxed);
    r4 = atomic_load_explicit(&x, memory_order_relaxed);
    return NULL;
}

int main() {
    pthread_t t1, t2, t3, t4;
    pthread_create(&t1, NULL, writer_x, NULL);
    pthread_create(&t2, NULL, writer_y, NULL);
    pthread_create(&t3, NULL, reader1, NULL);
    pthread_create(&t4, NULL, reader2, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    pthread_join(t3, NULL);
    pthread_join(t4, NULL);

    /* Reader1 sees x=1 then y=0 (x written first).
     * Reader2 sees y=1 then x=0 (y written first).
     * Under SC this is impossible — there must be a total order on writes. */
    assert(!(r1 == 1 && r2 == 0 && r3 == 1 && r4 == 0));

    return 0;
}
