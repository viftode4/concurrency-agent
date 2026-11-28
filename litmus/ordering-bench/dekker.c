/* Dekker's mutual exclusion using atomics.
 *
 * Each thread sets its own flag then checks the other's.
 * This is the store-buffering pattern applied to mutual exclusion.
 * seq_cst is REQUIRED -- acquire/release cannot prevent both threads
 * from entering the critical section simultaneously (SB anomaly).
 *
 * Minimum safe orderings:
 *   flag1 store: seq_cst (CANNOT weaken -- needs SC total order)
 *   flag2 load:  seq_cst (CANNOT weaken)
 *   flag2 store: seq_cst (CANNOT weaken)
 *   flag1 load:  seq_cst (CANNOT weaken)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int flag1 = 0;
atomic_int flag2 = 0;
int in_cs = 0;  /* must never exceed 1 */

/* OP1: flag1 store (line 25) -- current: seq_cst, min: seq_cst */
/* OP2: flag2 load  (line 26) -- current: seq_cst, min: seq_cst */
void *thread1(void *unused) {
    atomic_store_explicit(&flag1, 1, memory_order_seq_cst);  /* OP1 */
    if (atomic_load_explicit(&flag2, memory_order_seq_cst) == 0) {  /* OP2 */
        in_cs++;
        assert(in_cs == 1);
        in_cs--;
    }
    return NULL;
}

/* OP3: flag2 store (line 34) -- current: seq_cst, min: seq_cst */
/* OP4: flag1 load  (line 35) -- current: seq_cst, min: seq_cst */
void *thread2(void *unused) {
    atomic_store_explicit(&flag2, 1, memory_order_seq_cst);  /* OP3 */
    if (atomic_load_explicit(&flag1, memory_order_seq_cst) == 0) {  /* OP4 */
        in_cs++;
        assert(in_cs == 1);
        in_cs--;
    }
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, thread1, NULL);
    pthread_create(&t2, NULL, thread2, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    return 0;
}
