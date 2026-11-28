#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <unistd.h>

typedef struct {
    int state;
    int id;
} ThreadContext;

ThreadContext *mThread = NULL;

void* thread2_main(void* arg) {
    int mState = mThread->state;

    return NULL;
}

int main() {
    pthread_t pt;

    ThreadContext *temp_context = (ThreadContext*)malloc(sizeof(ThreadContext));
    temp_context->state = 200;
    temp_context->id = 1;

    printf("[Thread 1] Creating Thread 2...\n");
    pthread_create(&pt, NULL, thread2_main, NULL);

    mThread = temp_context;

    pthread_join(pt, NULL);
    free(temp_context);

    return 0;
}
