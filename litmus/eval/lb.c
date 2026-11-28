/* Load Buffering (LB) litmus test.
 *
 * Two threads each read one variable then write the other.
 * Under relaxed ordering, both reads can see the "future" writes.
 *
 * Bug type: weak_memory (load buffering)
 * Expected: GenMC under RC11 with relaxed atomics should find r1==1 && r2==1 reachable.
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int x = 0;
atomic_int y = 0;
int r1, r2;

void *thread1(void *unused) {
    r1 = atomic_load_explicit(&x, memory_order_relaxed);
    atomic_store_explicit(&y, 1, memory_order_relaxed);
    return NULL;
}

void *thread2(void *unused) {
    r2 = atomic_load_explicit(&y, memory_order_relaxed);
    atomic_store_explicit(&x, 1, memory_order_relaxed);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, thread1, NULL);
    pthread_create(&t2, NULL, thread2, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    /* Under SC: impossible for both to read 1. Under relaxed: possible via load buffering. */
    assert(!(r1 == 1 && r2 == 1));

    return 0;
}
