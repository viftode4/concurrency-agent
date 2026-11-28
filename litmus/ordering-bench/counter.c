/* Shared atomic counter with fetch_add.
 *
 * Multiple threads increment a counter. fetch_add is inherently atomic,
 * so relaxed ordering suffices -- there's no data guarded by the counter.
 * The only requirement is that the final value equals the sum of increments.
 *
 * Minimum safe orderings:
 *   fetch_add: relaxed  (no dependent data to publish)
 *   final load: relaxed (all threads joined, so happens-after all increments)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int counter = 0;

/* OP1: fetch_add (line 20) -- current: seq_cst, min: relaxed */
void *incrementer(void *unused) {
    for (int i = 0; i < 3; i++) {
        atomic_fetch_add_explicit(&counter, 1, memory_order_seq_cst);  /* OP1 */
    }
    return NULL;
}

int main() {
    pthread_t t1, t2, t3;
    pthread_create(&t1, NULL, incrementer, NULL);
    pthread_create(&t2, NULL, incrementer, NULL);
    pthread_create(&t3, NULL, incrementer, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    pthread_join(t3, NULL);

    /* OP2: final load (line 34) -- current: seq_cst, min: relaxed */
    int val = atomic_load_explicit(&counter, memory_order_seq_cst);  /* OP2 */
    assert(val == 9);

    return 0;
}
