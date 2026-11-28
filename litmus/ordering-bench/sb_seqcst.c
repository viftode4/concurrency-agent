/* Store Buffering with seq_cst fences.
 *
 * Two threads each store to their own variable then load the other's.
 * Under SC, at least one load must see 1. Under relaxed, both can see 0.
 * seq_cst is REQUIRED here -- acquire/release is insufficient to prevent
 * the store-buffering anomaly (SB needs total order on stores).
 *
 * Minimum safe orderings:
 *   x store:  seq_cst (CANNOT weaken -- SB needs SC)
 *   y load:   seq_cst (CANNOT weaken)
 *   y store:  seq_cst (CANNOT weaken)
 *   x load:   seq_cst (CANNOT weaken)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int x = 0;
atomic_int y = 0;
int r1, r2;

/* OP1: x store (line 26) -- current: seq_cst, min: seq_cst */
/* OP2: y load  (line 27) -- current: seq_cst, min: seq_cst */
void *thread1(void *unused) {
    atomic_store_explicit(&x, 1, memory_order_seq_cst);  /* OP1 */
    r1 = atomic_load_explicit(&y, memory_order_seq_cst); /* OP2 */
    return NULL;
}

/* OP3: y store (line 33) -- current: seq_cst, min: seq_cst */
/* OP4: x load  (line 34) -- current: seq_cst, min: seq_cst */
void *thread2(void *unused) {
    atomic_store_explicit(&y, 1, memory_order_seq_cst);  /* OP3 */
    r2 = atomic_load_explicit(&x, memory_order_seq_cst); /* OP4 */
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, thread1, NULL);
    pthread_create(&t2, NULL, thread2, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    /* Under SC: at least one must see 1. Relaxed allows r1==0 && r2==0. */
    assert(!(r1 == 0 && r2 == 0));

    return 0;
}
