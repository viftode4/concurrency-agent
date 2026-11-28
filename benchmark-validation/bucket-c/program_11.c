#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>

#define M 10
#define N 10
#define P 10
#define NUM_THREADS 4

int a[M][N][P];

int min_i = 0, min_j = 0, min_k = 0;
int max_i = 0, max_j = 0, max_k = 0;

void read_input() {
    for (int i = 0; i < M; i++) {
        for (int j = 0; j < N; j++) {
            for (int k = 0; k < P; k++) {
                a[i][j][k] = rand() % 1000;
            }
        }
    }
}

void* find_min_max(void* arg) {
    int thread_id = *(int*)arg;

    int chunk_size = M / NUM_THREADS;
    int start_i = thread_id * chunk_size;
    int end_i = (thread_id == NUM_THREADS - 1) ? M : start_i + chunk_size;

    for(int i = start_i; i < end_i; i++) {
        for(int j = 0; j < N; j++) {
            for(int k = 0; k < P; k++) {
                if(a[i][j][k] > a[max_i][max_j][max_k]) {
                    max_i = i;
                    max_j = j;
                    max_k = k;
                }

                if(a[i][j][k] < a[min_i][min_j][min_k]) {
                    min_i = i;
                    min_j = j;
                    min_k = k;
                }
            }
        }
    }
    return NULL;
}

int main() {
    pthread_t threads[NUM_THREADS];
    int thread_ids[NUM_THREADS];

    srand(42);
    read_input();

    for (int i = 0; i < NUM_THREADS; i++) {
        thread_ids[i] = i;
        if (pthread_create(&threads[i], NULL, find_min_max, &thread_ids[i]) != 0) {
            perror("Failed to create thread");
            return 1;
        }
    }

    for (int i = 0; i < NUM_THREADS; i++) {
        pthread_join(threads[i], NULL);
    }

    printf("Max value found at: [%d][%d][%d] = %d\n", max_i, max_j, max_k, a[max_i][max_j][max_k]);
    printf("Min value found at: [%d][%d][%d] = %d\n", min_i, min_j, min_k, a[min_i][min_j][min_k]);

    return 0;
}
