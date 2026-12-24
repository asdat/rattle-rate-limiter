# syntax=docker/dockerfile:1.7
# Offline test image for rattle-rate-limiter.
#
# Default target "test": the checks CI runs (Rust 1.92.0 MIR, Z3, replay
# fixtures, mutation tests). Every tool is installed at build time, so
#   docker build -f .oss-scanner/Dockerfile -t oss-rattle-rate-limiter .
#   docker run --rm --network none oss-rattle-rate-limiter
# runs the whole suite without network access.
#
# Target "native": the AnTT proof of the original Rattle source (./native.sh),
# using the pinned upstream toolchain. It needs linux/amd64 with AVX2 and a
# prebuilt compiler, because bootstrapping one takes hours and ~32 GiB RAM.
# Proving the standard library needs more than 4 GiB of memory; give the
# Docker VM 16 GiB, as on a standard GitHub-hosted runner.
# Put the trusted executable in a directory as "rattle" and run
#   docker build --platform linux/amd64 --target native \
#     --build-context rattle-compiler=/path/to/dir \
#     -f .oss-scanner/Dockerfile -t oss-rattle-rate-limiter-native .
#   docker run --rm --network none oss-rattle-rate-limiter-native
# The digest below must match, exactly as in asdat/setup-rattle.

# Overridden with --build-context rattle-compiler=DIR (DIR/rattle is the compiler).
FROM scratch AS rattle-compiler

FROM rust:1.92.0-slim-trixie@sha256:bf3368a992915f128293ac76917ab6e561e4dda883273c8f5c9f6f8ea37a378e AS native
ARG RATTLE_REV=3237c1496bb7566637d2bacf51c67d8c984d4e56
ARG RATTLE_SHA256=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
ARG BAZEL_VERSION=9.3.1
ARG BAZEL_SHA256=7f775b54bbec487efaf0f49ccda1d2ed02cd34f582edfdd6aeeec76e39ef585c
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl git gcc g++ libc6-dev python3 zstd \
 && rm -rf /var/lib/apt/lists/*
RUN test "$(uname -m)" = x86_64 && grep -qw avx2 /proc/cpuinfo \
 && curl --fail --silent --show-error --location --proto '=https' -o /usr/local/bin/bazel \
      "https://github.com/bazelbuild/bazel/releases/download/${BAZEL_VERSION}/bazel-${BAZEL_VERSION}-linux-x86_64" \
 && echo "${BAZEL_SHA256}  /usr/local/bin/bazel" | sha256sum -c - \
 && chmod 755 /usr/local/bin/bazel
RUN git init -q /opt/rattle \
 && git -C /opt/rattle fetch -q --depth=1 https://github.com/anthropics/rattle.git "${RATTLE_REV}" \
 && git -C /opt/rattle checkout -q --detach FETCH_HEAD \
 && test "$(git -C /opt/rattle rev-parse HEAD)" = "${RATTLE_REV}"
COPY --from=rattle-compiler rattle /opt/rattle/rattle/build/rattle
RUN echo "${RATTLE_SHA256}  /opt/rattle/rattle/build/rattle" | sha256sum -c - \
 && chmod 755 /opt/rattle/rattle/build/rattle
ENV RATTLE_HOME=/opt/rattle/rattle
WORKDIR /src
COPY . .
# Fetch every external repository and run the proof once, so the Bazel output
# base inside the image lets the same command run offline.
RUN ./native.sh
CMD ["./native.sh"]

# Default target (last stage): the offline test suite.
FROM rust:1.92.0-slim-trixie@sha256:bf3368a992915f128293ac76917ab6e561e4dda883273c8f5c9f6f8ea37a378e AS test
ENV RUSTUP_TOOLCHAIN=1.92.0
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv \
 && rm -rf /var/lib/apt/lists/*
RUN printf '%s\n' \
      'z3-solver==4.15.4.0 \' \
      '  --hash=sha256:7e103a6f203f505b8b8b8e5c931cc407c95b61556512d4921c1ddc0b3f41b08e \' \
      '  --hash=sha256:62c7e9cbdd711932301f29919ad9158de9b2f58b4d281dd259bbcd0a2f408ba1' \
      > /tmp/requirements.txt \
 && python3 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir --only-binary=:all: --require-hashes -r /tmp/requirements.txt \
 && rm /tmp/requirements.txt
ENV PATH=/opt/venv/bin:$PATH PYTHON=/opt/venv/bin/python
WORKDIR /src
COPY . .
# Fail the image build early if the suite is already broken.
RUN ./check.sh > /tmp/results.txt && diff -u VERIFICATION.txt /tmp/results.txt && rm -rf build /tmp/results.txt
CMD ["sh", "-c", "./check.sh > /tmp/results.txt && diff -u VERIFICATION.txt /tmp/results.txt && echo 'All checks passed'"]
