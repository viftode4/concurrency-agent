FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

# Install LLVM 17, build tools, and dependencies (24.04 has llvm-17 in repos)
RUN apt-get update && apt-get install -y \
    llvm-17 llvm-17-dev clang-17 \
    g++ cmake ninja-build git \
    autoconf automake \
    libffi-dev zlib1g-dev libedit-dev \
    python3 \
    && rm -rf /var/lib/apt/lists/*

# Build GenMC from source
RUN git clone --depth 1 https://github.com/mpi-sws/genmc.git /opt/genmc \
    && cd /opt/genmc \
    && mkdir build && cd build \
    && cmake .. -G Ninja \
        -DLLVM_DIR=/usr/lib/llvm-17/lib/cmake/llvm \
        -DCMAKE_BUILD_TYPE=Release \
    && ninja \
    && ninja install \
    && rm -rf /opt/genmc

# Fix PATH — genmc installs to /usr/local/bin/genmc/genmc
ENV PATH="/usr/local/bin/genmc:${PATH}"

# Verify installation
RUN genmc --version || true

WORKDIR /work
