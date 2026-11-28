/*
 * Multi-account ledger with concurrent credit transfers.
 * Worker threads move credits between accounts; a monitor snapshots
 * the total ledger balance and counts completed operations.
 */
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <sched.h>

#define N_ACC   10
#define N_WKR   8
#define N_OPS   400
#define INIT_V  200

static int             g_acct[N_ACC];
static pthread_mutex_t g_lk[N_ACC];
static volatile long   g_xfr = 0;
static volatile int    g_run = 1;

/* Simple deterministic PRNG seeded per-call. */
static unsigned rng(unsigned s)
{
    s ^= s << 13;
    s ^= s >> 17;
    s ^= s << 5;
    return s;
}

/* Transfer amt credits from account src to account dst. */
static void fn_xfer(int src, int dst, int amt)
{
    if (src == dst) return;

    pthread_mutex_lock(&g_lk[src]);
    int bal = g_acct[src];
    pthread_mutex_unlock(&g_lk[src]);

    if (bal < amt) return;

    sched_yield();

    pthread_mutex_lock(&g_lk[src]);
    g_acct[src] -= amt;
    pthread_mutex_unlock(&g_lk[src]);

    pthread_mutex_lock(&g_lk[dst]);
    g_acct[dst] += amt;
    pthread_mutex_unlock(&g_lk[dst]);

    g_xfr++;
}

static void *fn_wk(void *arg)
{
    int      id = (int)(long)arg;
    unsigned s  = (unsigned)(id * 2654435761u + 1);

    for (int i = 0; i < N_OPS; i++) {
        s = rng(s);
        int src = (int)(s % N_ACC);
        s = rng(s);
        int dst = (int)(s % N_ACC);
        s = rng(s);
        int amt = (int)(s % 30) + 1;
        fn_xfer(src, dst, amt);
        if ((i & 0x3f) == 0) sched_yield();
    }
    return NULL;
}

static void *fn_mn(void *arg)
{
    (void)arg;
    long snap_tot = 0;
    long snap_xfr = 0;

    while (g_run) {
        long t = 0;
        for (int i = 0; i < N_ACC; i++)
            t += g_acct[i];
        snap_tot = t;
        snap_xfr = g_xfr;
        (void)snap_tot;
        (void)snap_xfr;
        sched_yield();
    }
    return NULL;
}

int main(void)
{
    for (int i = 0; i < N_ACC; i++) {
        g_acct[i] = INIT_V;
        pthread_mutex_init(&g_lk[i], NULL);
    }

    pthread_t tw[N_WKR], tm;
    pthread_create(&tm, NULL, fn_mn, NULL);
    for (int i = 0; i < N_WKR; i++)
        pthread_create(&tw[i], NULL, fn_wk, (void*)(long)i);

    for (int i = 0; i < N_WKR; i++)
        pthread_join(tw[i], NULL);

    g_run = 0;
    pthread_join(tm, NULL);

    long total = 0;
    for (int i = 0; i < N_ACC; i++) total += g_acct[i];
    (void)total;

    for (int i = 0; i < N_ACC; i++)
        pthread_mutex_destroy(&g_lk[i]);
    return 0;
}
