#include <pthread.h>
#include <stdlib.h>

#define SLOTS 16
#define OPS 12000

typedef struct {
    int value;
    int valid;
} cell_t;

static cell_t g_cells[SLOTS];
static int g_write_cursor = 0;
static int g_read_cursor = 0;
static pthread_mutex_t g_cell_lock[SLOTS];

static void *producer(void *arg) {
    int base = (int)(long)arg * 100000;
    for (int i = 0; i < OPS; i++) {
        int slot = g_write_cursor % SLOTS;

        pthread_mutex_lock(&g_cell_lock[slot]);
        g_cells[slot].value = base + i;
        g_cells[slot].valid = 1;
        pthread_mutex_unlock(&g_cell_lock[slot]);

        g_write_cursor++;
    }
    return NULL;
}

static void *consumer(void *arg) {
    (void)arg;
    long checksum = 0;
    for (int i = 0; i < OPS * 2; i++) {
        int slot = g_read_cursor % SLOTS;

        pthread_mutex_lock(&g_cell_lock[slot]);
        if (g_cells[slot].valid) {
            checksum += g_cells[slot].value;
            g_cells[slot].valid = 0;
        }
        pthread_mutex_unlock(&g_cell_lock[slot]);

        g_read_cursor++;
    }
    (void)checksum;
    return NULL;
}

int main(void) {
    pthread_t p1, p2, c;

    for (int i = 0; i < SLOTS; i++) {
        g_cells[i].value = 0;
        g_cells[i].valid = 0;
        pthread_mutex_init(&g_cell_lock[i], NULL);
    }

    pthread_create(&p1, NULL, producer, (void *)1);
    pthread_create(&p2, NULL, producer, (void *)2);
    pthread_create(&c, NULL, consumer, NULL);

    pthread_join(p1, NULL);
    pthread_join(p2, NULL);
    pthread_join(c, NULL);

    for (int i = 0; i < SLOTS; i++) {
        pthread_mutex_destroy(&g_cell_lock[i]);
    }
    return 0;
}
