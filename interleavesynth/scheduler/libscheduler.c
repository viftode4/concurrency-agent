/**
 * libscheduler.c — LD_PRELOAD controlled concurrency scheduler
 *
 * Forces exact thread interleavings by intercepting pthread sync primitives.
 * Each thread gets a semaphore gate; the scheduler decides which thread runs
 * next based on a pre-loaded schedule file.
 *
 * Usage:
 *   gcc -shared -fPIC -o libscheduler.so libscheduler.c -ldl -lpthread
 *   LD_PRELOAD=./libscheduler.so SCHEDULER_SCHEDULE_FILE=schedule.txt ./target
 *
 * Schedule file format (one step per line):
 *   <thread_id> [operation]
 * where thread_id is 0-based creation order (0=main) and operation is advisory
 * ("any", "lock", "unlock", "cond_wait", etc.).
 *
 * Environment variables:
 *   SCHEDULER_SCHEDULE_FILE — path to schedule file (required)
 *   SCHEDULER_DEBUG — set to "1" for verbose stderr logging
 *   SCHEDULER_FALLBACK — "fifo" (default), "random", or "block"
 */

#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <pthread.h>
#include <semaphore.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

/* ─── Configuration ─── */

#define MAX_THREADS     64
#define MAX_SCHEDULE    4096
#define TRYLOCK_TIMEOUT_MS 100
#define MAX_OP_LEN      32

/* ─── Thread states ─── */

typedef enum {
    THREAD_NONE = 0,       /* slot unused */
    THREAD_RUNNING,        /* actively executing (gate was posted) */
    THREAD_WAITING_GATE,   /* blocked on its gate semaphore */
    THREAD_IN_COND_WAIT,   /* inside pthread_cond_wait */
    THREAD_EXITED,         /* thread has terminated */
} thread_state_t;

/* ─── Schedule step ─── */

typedef struct {
    int thread_id;
    char operation[MAX_OP_LEN];
} schedule_step_t;

/* ─── Fallback policy ─── */

typedef enum {
    FALLBACK_FIFO = 0,
    FALLBACK_RANDOM,
    FALLBACK_BLOCK,
} fallback_t;

/* ─── Global state ─── */

static struct {
    /* Thread registry */
    pthread_t   tids[MAX_THREADS];
    sem_t       gates[MAX_THREADS];
    thread_state_t states[MAX_THREADS];
    int         thread_count;           /* next creation-order index */
    pthread_mutex_t registry_lock;

    /* Schedule */
    schedule_step_t schedule[MAX_SCHEDULE];
    int         schedule_len;
    int         schedule_pos;           /* current position in schedule */
    pthread_mutex_t sched_lock;

    /* Configuration */
    fallback_t  fallback;
    int         debug;
    int         initialized;

    /* FIFO fallback state */
    int         fifo_next;
} g;

/* ─── Thread-local re-entrancy guard ─── */

static __thread int in_interceptor = 0;

/* ─── Original function pointers ─── */

static int (*real_pthread_mutex_lock)(pthread_mutex_t *) = NULL;
static int (*real_pthread_mutex_unlock)(pthread_mutex_t *) = NULL;
static int (*real_pthread_mutex_trylock)(pthread_mutex_t *) = NULL;
static int (*real_pthread_create)(pthread_t *, const pthread_attr_t *,
                                   void *(*)(void *), void *) = NULL;
static int (*real_pthread_join)(pthread_t, void **) = NULL;
static int (*real_pthread_cond_wait)(pthread_cond_t *, pthread_mutex_t *) = NULL;
static int (*real_pthread_cond_signal)(pthread_cond_t *) = NULL;
static int (*real_pthread_cond_broadcast)(pthread_cond_t *) = NULL;

/* ─── Debug logging ─── */

#define DBG(fmt, ...) do { \
    if (g.debug) fprintf(stderr, "[sched] " fmt "\n", ##__VA_ARGS__); \
} while (0)

/* ─── Resolve original symbols ─── */

static void resolve_symbols(void) {
    real_pthread_mutex_lock    = dlsym(RTLD_NEXT, "pthread_mutex_lock");
    real_pthread_mutex_unlock  = dlsym(RTLD_NEXT, "pthread_mutex_unlock");
    real_pthread_mutex_trylock = dlsym(RTLD_NEXT, "pthread_mutex_trylock");
    real_pthread_create        = dlsym(RTLD_NEXT, "pthread_create");
    real_pthread_join          = dlsym(RTLD_NEXT, "pthread_join");
    real_pthread_cond_wait     = dlsym(RTLD_NEXT, "pthread_cond_wait");
    real_pthread_cond_signal   = dlsym(RTLD_NEXT, "pthread_cond_signal");
    real_pthread_cond_broadcast= dlsym(RTLD_NEXT, "pthread_cond_broadcast");
}

/* ─── Thread index lookup ─── */

static int get_thread_index(void) {
    pthread_t self = pthread_self();
    /* No lock needed for reading — indices are append-only */
    for (int i = 0; i < g.thread_count; i++) {
        if (pthread_equal(self, g.tids[i]))
            return i;
    }
    return -1;
}

static int register_thread(pthread_t tid) {
    real_pthread_mutex_lock(&g.registry_lock);
    int idx = g.thread_count;
    if (idx >= MAX_THREADS) {
        real_pthread_mutex_unlock(&g.registry_lock);
        DBG("WARNING: too many threads, cannot register");
        return -1;
    }
    g.tids[idx] = tid;
    g.states[idx] = THREAD_WAITING_GATE;  /* starts gated (blocked on sem_wait) */
    sem_init(&g.gates[idx], 0, 0);
    g.thread_count++;
    real_pthread_mutex_unlock(&g.registry_lock);
    DBG("Registered thread %d (tid=%lu)", idx, (unsigned long)tid);
    return idx;
}

/* ─── Schedule loading ─── */

static void load_schedule(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) {
        fprintf(stderr, "[sched] ERROR: cannot open schedule file: %s\n", path);
        return;
    }

    char line[256];
    g.schedule_len = 0;
    while (fgets(line, sizeof(line), f) && g.schedule_len < MAX_SCHEDULE) {
        /* Skip empty lines and comments */
        char *p = line;
        while (*p == ' ' || *p == '\t') p++;
        if (*p == '\0' || *p == '\n' || *p == '#')
            continue;

        schedule_step_t *step = &g.schedule[g.schedule_len];
        char op[MAX_OP_LEN] = "any";
        if (sscanf(p, "%d %31s", &step->thread_id, op) >= 1) {
            strncpy(step->operation, op, MAX_OP_LEN - 1);
            step->operation[MAX_OP_LEN - 1] = '\0';
            g.schedule_len++;
        }
    }
    fclose(f);
    DBG("Loaded %d schedule steps from %s", g.schedule_len, path);
}

/* ─── Scheduler core ─── */

/**
 * Pick the next thread to run. Called while holding sched_lock.
 * Returns thread index, or -1 if no thread can proceed.
 */
static int pick_next_thread(void) {
    /* Phase 1: Follow the schedule */
    while (g.schedule_pos < g.schedule_len) {
        int tid = g.schedule[g.schedule_pos].thread_id;

        /* Validate thread ID */
        if (tid < 0 || tid >= g.thread_count) {
            DBG("Skipping invalid thread_id %d at step %d", tid, g.schedule_pos);
            g.schedule_pos++;
            continue;
        }

        /* Skip exited threads */
        if (g.states[tid] == THREAD_EXITED) {
            DBG("Skipping exited thread %d at step %d", tid, g.schedule_pos);
            g.schedule_pos++;
            continue;
        }

        /* Can only schedule threads that are waiting on their gate */
        if (g.states[tid] == THREAD_WAITING_GATE) {
            g.schedule_pos++;
            return tid;
        }

        /* Thread exists but isn't waiting on its gate.
         * RUNNING: already executing — skip this step (it will hit a sync
         *          point on its own). Deferring would livelock if the LLM
         *          includes steps for the main thread which rarely blocks.
         * IN_COND_WAIT: blocked in real cond_wait, can't be woken via gate —
         *               skip and try next step. */
        DBG("Thread %d not WAITING_GATE (state=%d), skipping step %d",
            tid, g.states[tid], g.schedule_pos);
        g.schedule_pos++;
    }

    /* Phase 2: Schedule exhausted, use fallback policy */
    switch (g.fallback) {
    case FALLBACK_FIFO: {
        /* Round-robin through waiting threads */
        for (int tries = 0; tries < g.thread_count; tries++) {
            int idx = (g.fifo_next + tries) % g.thread_count;
            if (g.states[idx] == THREAD_WAITING_GATE) {
                g.fifo_next = (idx + 1) % g.thread_count;
                DBG("Fallback FIFO: picking thread %d", idx);
                return idx;
            }
        }
        break;
    }
    case FALLBACK_RANDOM: {
        /* Collect waiting threads, pick randomly */
        int waiting[MAX_THREADS];
        int nwaiting = 0;
        for (int i = 0; i < g.thread_count; i++) {
            if (g.states[i] == THREAD_WAITING_GATE)
                waiting[nwaiting++] = i;
        }
        if (nwaiting > 0) {
            int pick = waiting[rand() % nwaiting];
            DBG("Fallback RANDOM: picking thread %d", pick);
            return pick;
        }
        break;
    }
    case FALLBACK_BLOCK:
        /* Don't schedule anyone — program will eventually deadlock/timeout */
        DBG("Fallback BLOCK: no thread scheduled");
        return -1;
    }

    return -1;
}

/**
 * Called at each sync point. The calling thread blocks on its gate,
 * and the scheduler picks the next thread to run.
 */
static void sync_point(const char *op) {
    if (!g.initialized) return;

    int idx = get_thread_index();
    if (idx < 0) return;

    real_pthread_mutex_lock(&g.sched_lock);

    /* Mark this thread as waiting */
    g.states[idx] = THREAD_WAITING_GATE;
    DBG("Thread %d hit sync point (%s), waiting on gate", idx, op);

    /* Try to schedule a thread (could be us or another) */
    int next = pick_next_thread();
    if (next >= 0) {
        g.states[next] = THREAD_RUNNING;
        DBG("Scheduling thread %d", next);
        sem_post(&g.gates[next]);
    }

    real_pthread_mutex_unlock(&g.sched_lock);

    /* Wait on our own gate */
    sem_wait(&g.gates[idx]);
}

/**
 * Notify the scheduler that a thread is done with a sync point
 * (e.g., after returning from mutex_lock). This lets the scheduler
 * know we're still alive and can schedule the next waiting thread.
 */
static void after_sync(void) {
    if (!g.initialized) return;

    real_pthread_mutex_lock(&g.sched_lock);

    /* Check if any thread is waiting and needs to be scheduled */
    int next = pick_next_thread();
    if (next >= 0) {
        g.states[next] = THREAD_RUNNING;
        DBG("After-sync: scheduling thread %d", next);
        sem_post(&g.gates[next]);
    }

    real_pthread_mutex_unlock(&g.sched_lock);
}

/* ─── Thread wrapper ─── */

typedef struct {
    void *(*start_routine)(void *);
    void *arg;
    int thread_idx;
} thread_wrapper_arg_t;

static void *thread_wrapper(void *varg) {
    thread_wrapper_arg_t *warg = (thread_wrapper_arg_t *)varg;
    void *(*start_routine)(void *) = warg->start_routine;
    void *arg = warg->arg;
    int idx = warg->thread_idx;
    free(warg);

    /* Update tid to the actual pthread_self() of this thread */
    real_pthread_mutex_lock(&g.registry_lock);
    g.tids[idx] = pthread_self();
    real_pthread_mutex_unlock(&g.registry_lock);

    /* Wait on gate before starting — scheduler will release us */
    DBG("Thread %d waiting on initial gate", idx);
    sem_wait(&g.gates[idx]);
    DBG("Thread %d started", idx);

    void *ret = start_routine(arg);

    /* Mark as exited */
    real_pthread_mutex_lock(&g.sched_lock);
    g.states[idx] = THREAD_EXITED;
    DBG("Thread %d exited", idx);

    /* Wake up next waiting thread */
    int next = pick_next_thread();
    if (next >= 0) {
        g.states[next] = THREAD_RUNNING;
        DBG("Thread %d exit: scheduling thread %d", idx, next);
        sem_post(&g.gates[next]);
    }
    real_pthread_mutex_unlock(&g.sched_lock);

    return ret;
}

/* ─── Interceptors ─── */

int pthread_mutex_lock(pthread_mutex_t *mutex) {
    if (!g.initialized || in_interceptor)
        return real_pthread_mutex_lock(mutex);

    in_interceptor = 1;
    sync_point("lock");

    /* Use trylock with timeout to detect meta-deadlocks */
    struct timespec start, now;
    clock_gettime(CLOCK_MONOTONIC, &start);

    while (1) {
        int ret = real_pthread_mutex_trylock(mutex);
        if (ret == 0) {
            in_interceptor = 0;
            return 0;
        }
        if (ret != EBUSY) {
            in_interceptor = 0;
            return ret;
        }

        /* Check timeout */
        clock_gettime(CLOCK_MONOTONIC, &now);
        long elapsed_ms = (now.tv_sec - start.tv_sec) * 1000 +
                          (now.tv_nsec - start.tv_nsec) / 1000000;
        if (elapsed_ms >= TRYLOCK_TIMEOUT_MS) {
            DBG("Meta-deadlock detected on mutex_lock (thread %d), "
                "yielding control", get_thread_index());
            /* Yield back to scheduler — let another thread proceed */
            after_sync();
            clock_gettime(CLOCK_MONOTONIC, &start);  /* reset timeout */
        }

        /* Brief sleep to avoid busy-waiting */
        usleep(100);
    }
}

int pthread_mutex_unlock(pthread_mutex_t *mutex) {
    if (!g.initialized || in_interceptor)
        return real_pthread_mutex_unlock(mutex);

    int ret = real_pthread_mutex_unlock(mutex);

    in_interceptor = 1;
    sync_point("unlock");
    in_interceptor = 0;

    return ret;
}

int pthread_create(pthread_t *thread, const pthread_attr_t *attr,
                   void *(*start_routine)(void *), void *arg) {
    if (!g.initialized)
        return real_pthread_create(thread, attr, start_routine, arg);

    /* Pre-register the thread to get its index */
    pthread_t dummy = 0;
    int idx = register_thread(dummy);
    if (idx < 0)
        return real_pthread_create(thread, attr, start_routine, arg);

    thread_wrapper_arg_t *warg = malloc(sizeof(thread_wrapper_arg_t));
    if (!warg)
        return ENOMEM;
    warg->start_routine = start_routine;
    warg->arg = arg;
    warg->thread_idx = idx;

    int ret = real_pthread_create(thread, attr, thread_wrapper, warg);
    if (ret != 0) {
        free(warg);
        return ret;
    }

    DBG("pthread_create: new thread index %d", idx);

    /* Block the creating thread at this sync point so the scheduler
     * controls execution order deterministically. Without this,
     * main races ahead and schedule steps get consumed out of order. */
    in_interceptor = 1;
    sync_point("create");
    in_interceptor = 0;

    return 0;
}

int pthread_join(pthread_t thread, void **retval) {
    if (!g.initialized || in_interceptor)
        return real_pthread_join(thread, retval);

    in_interceptor = 1;

    /* Before joining, yield to scheduler so other threads can finish */
    sync_point("join");

    int ret = real_pthread_join(thread, retval);
    in_interceptor = 0;
    return ret;
}

int pthread_cond_wait(pthread_cond_t *cond, pthread_mutex_t *mutex) {
    if (!g.initialized || in_interceptor)
        return real_pthread_cond_wait(cond, mutex);

    int idx = get_thread_index();
    in_interceptor = 1;

    /* Mark as in cond_wait so scheduler knows we're blocked */
    if (idx >= 0) {
        real_pthread_mutex_lock(&g.sched_lock);
        g.states[idx] = THREAD_IN_COND_WAIT;
        DBG("Thread %d entering cond_wait", idx);

        /* Schedule another thread since we're about to block */
        int next = pick_next_thread();
        if (next >= 0) {
            g.states[next] = THREAD_RUNNING;
            DBG("cond_wait: scheduling thread %d", next);
            sem_post(&g.gates[next]);
        }
        real_pthread_mutex_unlock(&g.sched_lock);
    }

    /* Do the real cond_wait (releases mutex, blocks until signaled) */
    int ret = real_pthread_cond_wait(cond, mutex);

    /* We've been woken up — re-enter the scheduling system */
    if (idx >= 0) {
        real_pthread_mutex_lock(&g.sched_lock);
        g.states[idx] = THREAD_RUNNING;
        real_pthread_mutex_unlock(&g.sched_lock);
    }

    in_interceptor = 0;
    return ret;
}

int pthread_cond_signal(pthread_cond_t *cond) {
    if (!g.initialized || in_interceptor)
        return real_pthread_cond_signal(cond);

    in_interceptor = 1;
    sync_point("cond_signal");

    int ret = real_pthread_cond_signal(cond);

    /* After signaling, a thread in cond_wait will wake up.
     * Mark any IN_COND_WAIT thread as WAITING_GATE so scheduler can pick it. */
    real_pthread_mutex_lock(&g.sched_lock);
    for (int i = 0; i < g.thread_count; i++) {
        if (g.states[i] == THREAD_IN_COND_WAIT) {
            g.states[i] = THREAD_WAITING_GATE;
            DBG("cond_signal: thread %d now WAITING_GATE", i);
            break;  /* signal wakes one thread */
        }
    }
    real_pthread_mutex_unlock(&g.sched_lock);

    in_interceptor = 0;
    return ret;
}

int pthread_cond_broadcast(pthread_cond_t *cond) {
    if (!g.initialized || in_interceptor)
        return real_pthread_cond_broadcast(cond);

    in_interceptor = 1;
    sync_point("cond_broadcast");

    int ret = real_pthread_cond_broadcast(cond);

    /* broadcast wakes all threads in cond_wait */
    real_pthread_mutex_lock(&g.sched_lock);
    for (int i = 0; i < g.thread_count; i++) {
        if (g.states[i] == THREAD_IN_COND_WAIT) {
            g.states[i] = THREAD_WAITING_GATE;
            DBG("cond_broadcast: thread %d now WAITING_GATE", i);
        }
    }
    real_pthread_mutex_unlock(&g.sched_lock);

    in_interceptor = 0;
    return ret;
}

/* ─── Initialization and cleanup ─── */

static void scheduler_cleanup(void) {
    if (!g.initialized) return;

    if (g.schedule_pos < g.schedule_len) {
        DBG("Schedule not fully consumed: %d/%d steps used",
            g.schedule_pos, g.schedule_len);
    }

    /* Release any threads still waiting (so program can exit) */
    for (int i = 0; i < g.thread_count; i++) {
        if (g.states[i] == THREAD_WAITING_GATE) {
            DBG("Cleanup: releasing stuck thread %d", i);
            sem_post(&g.gates[i]);
        }
    }

    for (int i = 0; i < g.thread_count; i++) {
        sem_destroy(&g.gates[i]);
    }

    DBG("Scheduler cleanup complete");
}

__attribute__((constructor))
static void scheduler_init(void) {
    resolve_symbols();

    memset(&g, 0, sizeof(g));
    pthread_mutex_init(&g.registry_lock, NULL);
    pthread_mutex_init(&g.sched_lock, NULL);

    /* Check for schedule file */
    const char *schedule_file = getenv("SCHEDULER_SCHEDULE_FILE");
    if (!schedule_file) {
        fprintf(stderr, "[sched] SCHEDULER_SCHEDULE_FILE not set, scheduler disabled\n");
        return;
    }

    /* Debug mode */
    const char *debug_env = getenv("SCHEDULER_DEBUG");
    g.debug = (debug_env && strcmp(debug_env, "1") == 0);

    /* Fallback policy */
    const char *fallback_env = getenv("SCHEDULER_FALLBACK");
    if (fallback_env) {
        if (strcmp(fallback_env, "random") == 0) g.fallback = FALLBACK_RANDOM;
        else if (strcmp(fallback_env, "block") == 0) g.fallback = FALLBACK_BLOCK;
        else g.fallback = FALLBACK_FIFO;
    }

    /* Load schedule */
    load_schedule(schedule_file);
    if (g.schedule_len == 0) {
        fprintf(stderr, "[sched] WARNING: empty schedule loaded\n");
    }

    /* Register the main thread (index 0) */
    register_thread(pthread_self());
    g.states[0] = THREAD_RUNNING;  /* main thread starts running */

    atexit(scheduler_cleanup);

    g.initialized = 1;
    DBG("Scheduler initialized: %d steps, fallback=%s",
        g.schedule_len,
        g.fallback == FALLBACK_FIFO ? "fifo" :
        g.fallback == FALLBACK_RANDOM ? "random" : "block");
}
