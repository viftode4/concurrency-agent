FROM ubuntu:22.04 AS build

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    clang-14 llvm-14 llvm-14-dev \
    libboost-dev libboost-test-dev libboost-system-dev \
    libc6-dev libstdc++6 \
    autoconf automake \
    ca-certificates \
    libffi-dev libz-dev \
    git make \
    && ln -sf /usr/lib/llvm-14/bin/llvm-config /usr/local/bin/llvm-config \
    && ln -sf /usr/bin/clang++-14 /usr/local/bin/clang++ \
    && ln -sf /usr/bin/clang-14 /usr/local/bin/clang \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth=1 https://github.com/nidhugg/nidhugg.git /nidhugg

# Fix autoconf 2.71 bug: AC_CHECK_HEADERS([ \ generates spurious space tokens in for loop
COPY patch_configure.py /tmp/patch_configure.py
RUN python3 /tmp/patch_configure.py /nidhugg/configure.ac

RUN cd /nidhugg \
    && autoreconf --install \
    && ./configure --prefix=/usr/local/ CXXFLAGS=-O2 \
        --with-llvm=/usr/lib/llvm-14 \
        CXX=clang++-14 CC=clang-14 \
    && make -j$(nproc) \
    && make install

FROM ubuntu:22.04
RUN apt-get update && apt-get install -y --no-install-recommends \
    clang-14 libboost-system1.74.0 libllvm14 \
    && ln -sf /usr/bin/clang-14 /usr/local/bin/clang \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

COPY --from=build /usr/local/bin/nidhugg /usr/local/bin/nidhugg
WORKDIR /work
