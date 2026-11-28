/* Message Passing with seq_cst (overstrong).
 *
 * Writer stores data then sets flag. Reader loads flag then data.
 * seq_cst is overkill here -- acquire/release on the flag suffices.
 * Data store can be relaxed since it's ordered by the flag's release.
 *
 * Minimum safe orderings:
 *   data store:  relaxed (ordered by flag release)
 *   flag store:  release
 *   flag load:   acquire
 *   data load:   relaxed (ordered by flag acquire)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int data = 0;
atomic_int flag = 0;
int r_flag, r_data;

/* OP1: data store (line 24) -- current: seq_cst, min: relaxed */
/* OP2: flag store (line 25) -- current: seq_cst, min: release */
void *writer(void *unused) {
    atomic_store_explicit(&data, 42, memory_order_seq_cst);  /* OP1 */
    atomic_store_explicit(&flag, 1, memory_order_seq_cst);   /* OP2 */
    return NULL;
}

/* OP3: flag load (line 32) -- current: seq_cst, min: acquire */
/* OP4: data load (line 33) -- current: seq_cst, min: relaxed */
void *reader(void *unused) {
    r_flag = atomic_load_explicit(&flag, memory_order_seq_cst);  /* OP3 */
    r_data = atomic_load_explicit(&data, memory_order_seq_cst);  /* OP4 */
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, writer, NULL);
    pthread_create(&t2, NULL, reader, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    /* If reader sees flag==1, it must see data==42. */
    assert(!(r_flag == 1 && r_data == 0));

    return 0;
}
