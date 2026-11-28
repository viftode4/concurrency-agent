/*
 * Concurrent task-dispatch buffer with a circular slot pool.
 * Multiple workers claim slots, perform local computation, and record results.
 * Reader threads aggregate completed entries; a verifier scans for consistency.
 */
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <sched.h>

#define N_WKR   8
#define N_RDR   2
#define N_SLT   32
#define N_OPS   500

typedef struct {
    int   src;
    int   seq;
    long  res;
    int   flag;
    int   gen;
} rec_t;

static rec_t            g_buf[N_SLT];
static pthread_mutex_t  g_lk[N_SLT];
static int              g_k   = 0;
static volatile int     g_run = 1;

static long             g_out[N_WKR];
static int              g_ocnt[N_WKR];
static pthread_mutex_t  g_olk;

static int g_claim(void)
{
    int s = g_k % N_SLT;
    g_k++;
    return s;
}

static long fn_calc(int id, int op)
{
    long v = (long)(id + 1);
    for (int j = 0; j <= (op & 0x7); j++)
        v = v * 31 + (op - j) * 7 + id;
    return v ^ (v >> 17);
}

static void *fn_wk(void *arg)
{
    int  id  = (int)(long)arg;
    long acc = 0;
    int  cnt = 0;

    for (int i = 0; i < N_OPS; i++) {
        int  s = g_claim();
        long v = fn_calc(id, i);

        pthread_mutex_lock(&g_lk[s]);
        g_buf[s].src  = id;
        g_buf[s].seq  = i;
        g_buf[s].res  = v;
        g_buf[s].gen += 1;
        g_buf[s].flag = 1;
        pthread_mutex_unlock(&g_lk[s]);

        acc += v;
        cnt++;
        if ((i & 0x3f) == 0) sched_yield();
    }

    pthread_mutex_lock(&g_olk);
    g_out[id]  = acc;
    g_ocnt[id] = cnt;
    pthread_mutex_unlock(&g_olk);
    return NULL;
}

static void *fn_rd(void *arg)
{
    (void)arg;
    long acc = 0;

    while (g_run) {
        for (int s = 0; s < N_SLT; s++) {
            pthread_mutex_lock(&g_lk[s]);
            if (g_buf[s].flag) {
                acc += g_buf[s].res;
                g_buf[s].flag = 0;
            }
            pthread_mutex_unlock(&g_lk[s]);
        }
        sched_yield();
    }
    (void)acc;
    return NULL;
}

static void *fn_vf(void *arg)
{
    (void)arg;
    int errs = 0;

    while (g_run) {
        for (int s = 0; s < N_SLT; s++) {
            pthread_mutex_lock(&g_lk[s]);
            if (g_buf[s].flag) {
                if (g_buf[s].src < 0 || g_buf[s].src >= N_WKR) errs++;
                if (g_buf[s].gen < 1)                           errs++;
            }
            pthread_mutex_unlock(&g_lk[s]);
        }
        sched_yield();
    }
    (void)errs;
    return NULL;
}

int main(void)
{
    memset(g_buf,  0, sizeof g_buf);
    memset(g_out,  0, sizeof g_out);
    memset(g_ocnt, 0, sizeof g_ocnt);
    pthread_mutex_init(&g_olk, NULL);
    for (int i = 0; i < N_SLT; i++)
        pthread_mutex_init(&g_lk[i], NULL);

    pthread_t tw[N_WKR], tr[N_RDR], tv;
    pthread_create(&tv, NULL, fn_vf, NULL);
    for (int i = 0; i < N_RDR; i++)
        pthread_create(&tr[i], NULL, fn_rd, NULL);
    for (int i = 0; i < N_WKR; i++)
        pthread_create(&tw[i], NULL, fn_wk, (void*)(long)i);

    for (int i = 0; i < N_WKR; i++)
        pthread_join(tw[i], NULL);

    g_run = 0;
    for (int i = 0; i < N_RDR; i++)
        pthread_join(tr[i], NULL);
    pthread_join(tv, NULL);

    long tot = 0;
    int  ops = 0;
    for (int i = 0; i < N_WKR; i++) { tot += g_out[i]; ops += g_ocnt[i]; }
    (void)tot; (void)ops;

    pthread_mutex_destroy(&g_olk);
    for (int i = 0; i < N_SLT; i++)
        pthread_mutex_destroy(&g_lk[i]);
    return 0;
}
