/* Message Passing (MP) litmus test.
 *
 * Thread 1 writes data then sets a flag.
 * Thread 2 reads the flag then reads data.
 * Without acquire/release, thread 2 can see the flag but stale data.
 *
 * Bug type: weak_memory (message passing)
 * Expected: GenMC with relaxed atomics should find flag==1 && data==0 reachable.
 */

#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>

atomic_int data = 0;
atomic_int flag = 0;
int r_flag, r_data;

void *writer(void *unused) {
    atomic_store_explicit(&data, 42, memory_order_relaxed);
    atomic_store_explicit(&flag, 1, memory_order_relaxed);
    return NULL;
}

void *reader(void *unused) {
    r_flag = atomic_load_explicit(&flag, memory_order_relaxed);
    r_data = atomic_load_explicit(&data, memory_order_relaxed);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, writer, NULL);
    pthread_create(&t2, NULL, reader, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    /* If we see the flag, we should see the data. Fails under relaxed. */
    assert(!(r_flag == 1 && r_data == 0));

    return 0;
}
