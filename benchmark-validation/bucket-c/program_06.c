#include <pthread.h>
#include <unistd.h>

static pthread_mutex_t left = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t right = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t gate = PTHREAD_MUTEX_INITIALIZER;
static int go = 0;

static void *left_then_right(void *arg) {
    (void)arg;
    pthread_mutex_lock(&left);
    pthread_mutex_lock(&gate);
    go = 1;
    pthread_mutex_unlock(&gate);
    usleep(2000);
    pthread_mutex_lock(&right);
    pthread_mutex_unlock(&right);
    pthread_mutex_unlock(&left);
    return NULL;
}

static void *right_then_left(void *arg) {
    (void)arg;
    pthread_mutex_lock(&right);
    while (1) {
        pthread_mutex_lock(&gate);
        int ready = go;
        pthread_mutex_unlock(&gate);
        if (ready) {
            break;
        }
        usleep(100);
    }
    pthread_mutex_lock(&left);
    pthread_mutex_unlock(&left);
    pthread_mutex_unlock(&right);
    return NULL;
}

int main(void) {
    pthread_t a, b;
    pthread_create(&a, NULL, left_then_right, NULL);
    pthread_create(&b, NULL, right_then_left, NULL);
    pthread_join(a, NULL);
    pthread_join(b, NULL);
    return 0;
}
