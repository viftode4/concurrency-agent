/* Publish-Subscribe: one writer, two readers.
 *
 * Writer publishes data then sets a flag. Both readers spin on flag,
 * then read data. Same as message passing but with multiple consumers.
 *
 * Minimum safe orderings:
 *   data store:  relaxed  (ordered by flag release)
 *   flag store:  release  (publishes data to all readers)
 *   flag load:   acquire  (each reader acquires published data)
 *   data load:   relaxed  (ordered by flag acquire)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

int message = 0;
atomic_int published = 0;
int seen1 = -1, seen2 = -1;

/* OP1: published store (line 24) -- current: seq_cst, min: release */
void *publisher(void *unused) {
    message = 99;
    atomic_store_explicit(&published, 1, memory_order_seq_cst);  /* OP1 */
    return NULL;
}

/* OP2: published load (line 31) -- current: seq_cst, min: acquire */
void *subscriber1(void *unused) {
    while (atomic_load_explicit(&published, memory_order_seq_cst) == 0)  /* OP2 */
        ;
    seen1 = message;
    return NULL;
}

/* OP3: published load (line 38) -- current: seq_cst, min: acquire */
void *subscriber2(void *unused) {
    while (atomic_load_explicit(&published, memory_order_seq_cst) == 0)  /* OP3 */
        ;
    seen2 = message;
    return NULL;
}

int main() {
    pthread_t tp, ts1, ts2;
    pthread_create(&tp, NULL, publisher, NULL);
    pthread_create(&ts1, NULL, subscriber1, NULL);
    pthread_create(&ts2, NULL, subscriber2, NULL);
    pthread_join(tp, NULL);
    pthread_join(ts1, NULL);
    pthread_join(ts2, NULL);

    assert(seen1 == 99);
    assert(seen2 == 99);

    return 0;
}
