#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <stdint.h>

#define B_SZ 1048576

struct log_ctx {
    char* buf;
    size_t idx;
    pthread_mutex_t m;
};

void init_log(struct log_ctx* c) {
    c->buf = malloc(B_SZ);
    c->idx = 0;
    pthread_mutex_init(&c->m, NULL);
}

void format_hex(char* out, const uint8_t* in, size_t len) {
    const char hex[] = "0123456789abcdef";
    for (size_t i = 0; i < len; i++) {
        out[i*2] = hex[in[i] >> 4];
        out[i*2+1] = hex[in[i] & 0xf];
    }
    out[len*2] = '\0';
}

void* write_events(void* arg) {
    struct log_ctx* c = arg;
    uint8_t raw[16];
    char msg[128];

    for (int i = 0; i < 15000; i++) {
        for (int j = 0; j < 16; j++) {
            raw[j] = (uint8_t)(i + j);
        }

        char hexstr[33];
        format_hex(hexstr, raw, 16);

        int len = snprintf(msg, sizeof(msg), "EVT %08x: %s\n", i, hexstr);
        if (len < 0) continue;

        pthread_mutex_lock(&c->m);
        size_t cur = c->idx;
        if (cur + len < B_SZ) {
            c->idx += len;
        } else {
            cur = 0;
            c->idx = len;
        }
        pthread_mutex_unlock(&c->m);

        memcpy(c->buf + cur, msg, len);
    }
    return NULL;
}

int main(void) {
    struct log_ctx c;
    init_log(&c);

    pthread_t t[4];
    for (int i = 0; i < 4; i++) {
        pthread_create(&t[i], NULL, write_events, &c);
    }

    for (int i = 0; i < 4; i++) {
        pthread_join(t[i], NULL);
    }

    free(c.buf);
    return 0;
}
