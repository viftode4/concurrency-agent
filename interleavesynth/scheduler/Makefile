CC ?= gcc
CFLAGS = -shared -fPIC -Wall -Wextra -O2
LDFLAGS = -ldl -lpthread

.PHONY: all clean

all: libscheduler.so

libscheduler.so: libscheduler.c
	$(CC) $(CFLAGS) -o $@ $< $(LDFLAGS)

clean:
	rm -f libscheduler.so
