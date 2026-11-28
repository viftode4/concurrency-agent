/* Store Buffering (SB) litmus test.
 *
 * Two threads each write to their own variable then read the other's.
 * Under sequential consistency, at least one thread must see the other's write.
 * Under relaxed ordering, BOTH reads can return 0 (the weak outcome).
 *
 * Bug type: weak_memory (store buffering)
 * Expected: GenMC under RC11 with relaxed atomics should find r1==0 && r2==0 reachable.
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int x = 0;
atomic_int y = 0;
int r1, r2;

void *thread1(void *unused) {
    atomic_store_explicit(&x, 1, memory_order_relaxed);
    r1 = atomic_load_explicit(&y, memory_order_relaxed);
    return NULL;
}

void *thread2(void *unused) {
    atomic_store_explicit(&y, 1, memory_order_relaxed);
    r2 = atomic_load_explicit(&x, memory_order_relaxed);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, thread1, NULL);
    pthread_create(&t2, NULL, thread2, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    /* Under SC: impossible. Under relaxed: reachable via store buffering. */
    assert(!(r1 == 0 && r2 == 0));

    return 0;
}
