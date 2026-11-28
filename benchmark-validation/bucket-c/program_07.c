#include <pthread.h>
#include <assert.h>

#define BUYERS 3
#define ROUNDS 4000

static int inventory = 2;
static int failed_orders = 0;
static pthread_mutex_t inv_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t fail_lock = PTHREAD_MUTEX_INITIALIZER;

static void *buyer(void *arg) {
    (void)arg;
    for (int i = 0; i < ROUNDS; i++) {
        int can_buy = 0;

        pthread_mutex_lock(&inv_lock);
        if (inventory > 0) {
            can_buy = 1;
        }
        pthread_mutex_unlock(&inv_lock);

        if (can_buy) {
            pthread_mutex_lock(&inv_lock);
            inventory--;
            pthread_mutex_unlock(&inv_lock);
        } else {
            pthread_mutex_lock(&fail_lock);
            failed_orders++;
            pthread_mutex_unlock(&fail_lock);
        }
    }
    return NULL;
}

int main(void) {
    pthread_t th[BUYERS];
    for (int i = 0; i < BUYERS; i++) {
        pthread_create(&th[i], NULL, buyer, NULL);
    }
    for (int i = 0; i < BUYERS; i++) {
        pthread_join(th[i], NULL);
    }

    assert(inventory >= 0);
    return 0;
}
