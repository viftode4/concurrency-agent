/* Double-Checked Locking pattern.
 *
 * One thread initializes data behind a flag. Other threads check the flag
 * WITHOUT taking the lock (fast path). The fast-path load MUST be acquire
 * to see the initialized data. The store MUST be release to publish it.
 * The reader asserts correctness INSIDE the thread (not after join),
 * so pthread_join cannot provide the ordering.
 *
 * Minimum safe orderings:
 *   init_done load (fast path):  acquire (must see published data)
 *   init_done load (under lock): relaxed (mutex provides ordering)
 *   init_done store:             release (publishes data to fast-path readers)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int init_done = 0;
pthread_mutex_t init_mutex = PTHREAD_MUTEX_INITIALIZER;
int resource_a = 0;
int resource_b = 0;

void ensure_init(void) {
    /* OP1: init_done load fast path (line 27) -- current: seq_cst, min: acquire */
    if (atomic_load_explicit(&init_done, memory_order_seq_cst) == 1)  /* OP1 */
        return;

    pthread_mutex_lock(&init_mutex);
    /* OP2: init_done load under lock (line 32) -- current: seq_cst, min: relaxed */
    if (atomic_load_explicit(&init_done, memory_order_seq_cst) == 0) {  /* OP2 */
        resource_a = 10;
        resource_b = 20;
        /* OP3: init_done store (line 36) -- current: seq_cst, min: release */
        atomic_store_explicit(&init_done, 1, memory_order_seq_cst);  /* OP3 */
    }
    pthread_mutex_unlock(&init_mutex);
}

void *initializer(void *unused) {
    ensure_init();
    return NULL;
}

void *reader(void *unused) {
    ensure_init();
    /* Assert INSIDE the thread -- pthread_join can't save us */
    assert(resource_a == 10);
    assert(resource_b == 20);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    /* t1 initializes, t2 uses the fast path */
    pthread_create(&t1, NULL, initializer, NULL);
    pthread_create(&t2, NULL, reader, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    return 0;
}
