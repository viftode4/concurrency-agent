/**
 * bank_account.c — Non-atomic bank transfer with balance check.
 * Bug: Transfer reads balance, checks, then writes — another thread
 *      can interleave between check and write causing negative balance.
 * Known bug type: atomicity_violation
 */
#include <pthread.h>
#include <stdio.h>

int balance_a = 100;
int balance_b = 100;

void *transfer_a_to_b(void *arg) {
    for (int i = 0; i < 50; i++) {
        int amount = 3;
        // ATOMICITY VIOLATION: check and modify are not atomic
        if (balance_a >= amount) {
            balance_a -= amount;
            balance_b += amount;
        }
    }
    return NULL;
}

void *transfer_b_to_a(void *arg) {
    for (int i = 0; i < 50; i++) {
        int amount = 3;
        // ATOMICITY VIOLATION: check and modify are not atomic
        if (balance_b >= amount) {
            balance_b -= amount;
            balance_a += amount;
        }
    }
    return NULL;
}

int main() {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, transfer_a_to_b, NULL);
    pthread_create(&t2, NULL, transfer_b_to_a, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    printf("Balance A: %d, Balance B: %d, Total: %d (expected 200)\n",
           balance_a, balance_b, balance_a + balance_b);
    return 0;
}
