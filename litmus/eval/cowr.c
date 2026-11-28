/* Coherence Write-Read (CoWR) litmus test.
 *
 * Thread 1 writes x=1, thread 2 writes x=2, thread 1 reads x.
 * Per-location coherence requires: if T1 reads x=2, then x=1 must have
 * happened before x=2. But with relaxed atomics and no ordering, T1 might
 * see its own write (x=1) even after T2 writes x=2.
 *
 * Note: Under RC11, per-location coherence is guaranteed even for relaxed.
 * This test verifies that coherence holds (should NOT trigger assertion).
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int x = 0;
int r1;

void *thread1(void *unused) {
    atomic_store_explicit(&x, 1, memory_order_relaxed);
    r1 = atomic_load_explicit(&x, memory_order_relaxed);
    return NULL;
}

void *thread2(void *unused) {
    atomic_store_explicit(&x, 2, memory_order_relaxed);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, thread1, NULL);
    pthread_create(&t2, NULL, thread2, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    /* r1 must be >= 1 (T1 wrote 1 before reading).
     * r1 can be 1 or 2 depending on ordering, but never 0. */
    assert(r1 >= 1);

    return 0;
}
