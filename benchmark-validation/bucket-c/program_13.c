#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>

char mContent[] = "Hello";
int mOffset = 0;
int mLength = 5;

void* thread1_paint(void* arg) {
    while (1) {
        int index = mOffset + mLength - 1;

        if (index >= 5 || index < 0) {
            printf("Calculated Index: %d \n", index);
            exit(1);
        }

        char c = mContent[index];
    }
    return NULL;
}

void* thread2_reflow(void* arg) {
    while (1) {
        mOffset = 0;
        mLength = 5;

        mOffset = 4;

        mLength = 1;
    }
    return NULL;
}

int main() {
    pthread_t t1, t2;

    pthread_create(&t1, NULL, thread1_paint, NULL);
    pthread_create(&t2, NULL, thread2_reflow, NULL);

    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    return 0;
}
