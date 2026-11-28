/**
 * producer_consumer.c — Broken producer-consumer with shared buffer.
 * Bug: No synchronization on buffer access; producer and consumer
 *      can simultaneously read/write the buffer and count.
 * Known bug type: data_race
 */
#include <pthread.h>
#include <stdio.h>

#define BUF_SIZE 8

int buffer[BUF_SIZE];
int count = 0;

void *producer(void *arg) {
    for (int i = 0; i < 100; i++) {
        // DATA RACE: count read and write without synchronization
        if (count < BUF_SIZE) {
            buffer[count] = i;  // DATA RACE: buffer write
            count++;            // DATA RACE: count increment
        }
    }
    return NULL;
}

void *consumer(void *arg) {
    int consumed = 0;
    for (int i = 0; i < 100; i++) {
        // DATA RACE: count read and write without synchronization
        if (count > 0) {
            count--;                   // DATA RACE: count decrement
            int val = buffer[count];   // DATA RACE: buffer read
            consumed++;
        }
    }
    printf("Consumed: %d items\n", consumed);
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, producer, NULL);
    pthread_create(&t2, NULL, consumer, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    printf("Final count: %d\n", count);
    return 0;
}
