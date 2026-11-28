/*
 * Three-pool resource allocator.
 * Transactions operate on pairs of resource pools.
 * Each of the three transaction types acquires two pool-level locks in a fixed order to update cross-pool accounting.
 */
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <sched.h>

#define N_ENT   24
#define N_RND   60
#define N_TXT   3       /* threads per transaction type */

static int             g_pa[N_ENT];
static int             g_pb[N_ENT];
static int             g_pc[N_ENT];
static pthread_mutex_t g_ma;
static pthread_mutex_t g_mb;
static pthread_mutex_t g_mc;

static long            g_ca = 0;
static long            g_cb = 0;
static long            g_cc = 0;

static void do_work(int *pool, int n, int id, int rnd)
{
    for (int i = 0; i < n; i++) {
        pool[i] += (id + 1) * (rnd % 7 + 1);
        pool[i] ^= (pool[i] >> 3);
    }
}

static long pool_sum(const int *pool, int n)
{
    long s = 0;
    for (int i = 0; i < n; i++) s += pool[i];
    return s;
}

static void *fn_tx(void *arg)
{
    int id = (int)(long)arg;

    for (int r = 0; r < N_RND; r++) {
        pthread_mutex_lock(&g_ma);
        do_work(g_pa, N_ENT, id, r);
        sched_yield();
        pthread_mutex_lock(&g_mb);
        do_work(g_pb, N_ENT, id, r);
        g_ca += pool_sum(g_pa, N_ENT / 4);
        pthread_mutex_unlock(&g_mb);
        pthread_mutex_unlock(&g_ma);
    }
    return NULL;
}

static void *fn_ty(void *arg)
{
    int id = (int)(long)arg;

    for (int r = 0; r < N_RND; r++) {
        pthread_mutex_lock(&g_mb);
        do_work(g_pb, N_ENT, id, r);
        sched_yield();
        pthread_mutex_lock(&g_mc);
        do_work(g_pc, N_ENT, id, r);
        g_cb += pool_sum(g_pb, N_ENT / 4);
        pthread_mutex_unlock(&g_mc);
        pthread_mutex_unlock(&g_mb);
    }
    return NULL;
}

static void *fn_tz(void *arg)
{
    int id = (int)(long)arg;

    for (int r = 0; r < N_RND; r++) {
        pthread_mutex_lock(&g_mc);
        do_work(g_pc, N_ENT, id, r);
        sched_yield();
        pthread_mutex_lock(&g_ma);
        do_work(g_pa, N_ENT, id, r);
        g_cc += pool_sum(g_pc, N_ENT / 4);
        pthread_mutex_unlock(&g_ma);
        pthread_mutex_unlock(&g_mc);
    }
    return NULL;
}

int main(void)
{
    memset(g_pa, 1, sizeof g_pa);
    memset(g_pb, 1, sizeof g_pb);
    memset(g_pc, 1, sizeof g_pc);
    pthread_mutex_init(&g_ma, NULL);
    pthread_mutex_init(&g_mb, NULL);
    pthread_mutex_init(&g_mc, NULL);

    pthread_t tx[N_TXT], ty[N_TXT], tz[N_TXT];
    for (int i = 0; i < N_TXT; i++) {
        pthread_create(&tx[i], NULL, fn_tx, (void*)(long)(i));
        pthread_create(&ty[i], NULL, fn_ty, (void*)(long)(i + N_TXT));
        pthread_create(&tz[i], NULL, fn_tz, (void*)(long)(i + N_TXT * 2));
    }
    for (int i = 0; i < N_TXT; i++) {
        pthread_join(tx[i], NULL);
        pthread_join(ty[i], NULL);
        pthread_join(tz[i], NULL);
    }

    (void)(g_ca + g_cb + g_cc);

    pthread_mutex_destroy(&g_ma);
    pthread_mutex_destroy(&g_mb);
    pthread_mutex_destroy(&g_mc);
    return 0;
}
