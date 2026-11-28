/* Message Passing with acquire/release (correctly synchronized).
 *
 * Same as mp.c but uses release store and acquire load for the flag.
 * This SHOULD be bug-free — GenMC should find no errors.
 * Useful as a negative test case (sanity check).
 *
 * Bug type: none (correctly synchronized)
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int data = 0;
atomic_int flag = 0;
int r_flag, r_data;

void *writer(void *unused) {
    atomic_store_explicit(&data, 42, memory_order_relaxed);
    atomic_store_explicit(&flag, 1, memory_order_release);
    return NULL;
}

void *reader(void *unused) {
    r_flag = atomic_load_explicit(&flag, memory_order_acquire);
    if (r_flag == 1) {
        r_data = atomic_load_explicit(&data, memory_order_relaxed);
    }
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, writer, NULL);
    pthread_create(&t2, NULL, reader, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    /* With acquire/release: if flag==1, data must be 42. */
    assert(!(r_flag == 1 && r_data == 0));

    return 0;
}
