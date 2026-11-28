/**
 * Ticket Lock
 *
 * Fair spinlock using fetch-and-add for ticket numbers.
 *
 * Expected optimal orderings:
 *   - ticket fetch_add: relaxed (just need unique number)
 *   - now_serving load (spin): acquire
 *   - now_serving store (unlock): release
 */

#include <pthread.h>
#include <assert.h>
#include <stdatomic.h>

#ifdef VSYNC_VERIFICATION_GENMC
#include <genmc.h>
#else
#define __VERIFIER_loop_begin()
#define __VERIFIER_spin_start()
#define __VERIFIER_spin_end(c) (c)
#endif

atomic_int ticket_next = 0;
atomic_int now_serving = 0;
int shared_counter = 0;

void ticket_lock(void) {
    int my_ticket = atomic_fetch_add_explicit(&ticket_next, 1, memory_order_seq_cst);
    for (__VERIFIER_loop_begin();;) {
        __VERIFIER_spin_start();
        if (atomic_load_explicit(&now_serving, memory_order_seq_cst) == my_ticket)
            break;
        __VERIFIER_spin_end(0);
    }
}

void ticket_unlock(void) {
    int cur = atomic_load_explicit(&now_serving, memory_order_seq_cst);
    atomic_store_explicit(&now_serving, cur + 1, memory_order_seq_cst);
}

void *worker(void *arg) {
    ticket_lock();
    shared_counter++;
    ticket_unlock();
    return NULL;
}

int main(void) {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, worker, NULL);
    pthread_create(&t2, NULL, worker, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    assert(shared_counter == 2);
    return 0;
}
