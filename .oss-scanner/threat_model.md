# Threat model: Rattle Rate Limiter

A token-bucket kernel (`limiter/src/lib.rt`) with one token per logical tick up to a fixed capacity. It returns allow, wait with an exact retry delay, or invalid. It has no I/O, storage or network code. It is a research prototype.

## In-scope code

- `limiter/src/lib.rt`: the Rattle kernel and its contracts. Main target.
- `proof/verify.py`, `proof/source.py`, `proof/mir.py`: the independent specification and the two symbolic interpreters. A soundness gap here is a finding.
- `check.sh`, `compile.sh` (if present), `tests/mutations.py`, `tests/*.txt` and `tests/*.expected`: the pipeline that strips contracts, compiles checked MIR and compares outputs.
- `replay.rs`: the example host. In scope only for parsing and for keeping exactly the state the kernel returns.
- `limiter/proofs/Lib.antt`, `limiter/BUILD.bazel`, `native.sh`: the native AnTT proof wiring.

## Adversarial inputs

- Every argument of `step`: `capacity`, `tokens`, `last`, `now`, `cost`, any u64. `now` may come from an untrusted or skewed clock and can move backwards.
- Request lines and the capacity argument of the example host `replay.rs`.

The host is trusted to pass back the state the kernel returned and to serialize calls. Within that model, an attacker controls every command field.

## Properties that must hold

- Rate: admitted cost plus remaining tokens never exceeds the balance plus elapsed ticks; burst never exceeds capacity.
- Clock rollback: `now < last` is rejected and preserves state.
- Retry: the returned delay is the earliest tick that admits the request when nothing else consumes tokens.
- Admission in both directions, monotone `last`, and no overflow even for gaps of 2^64 − 1 ticks.

## Out of scope

- Authentication and authorization of callers, roles and agents. Every README makes the host responsible for this; the kernel trusts the values it is given.
- Storage, crash recovery, concurrency and serialization of transitions. The host must serialize calls and commit every returned field atomically; two workers reading stale state can break the global invariants by design.
- Bugs in the upstream Rattle compiler, AnTT, rustc or Z3. Report those upstream (https://github.com/anthropics/rattle). A bug in this repository's own checkers (`proof/*.py`, `check.sh`, `compile.sh`, `tests/mutations.py`) that lets a wrong kernel pass *is* in scope.
- The GitHub workflows that bootstrap the compiler (hours of CPU on hosted runners) and their runtime cost.
- Behaviour the README documents as a limitation, unless the code does something different from the documentation.
- Choice of tick length and shared epoch. The host must supply a monotonic tick; key eviction in a real host refills a bucket.

## Severity rubric

- **Critical:** An admitted sequence that exceeds `capacity + elapsed ticks` (rate-limit bypass).
- **High:** A clock rollback or a stale tick that refills or admits, a balance above capacity, a reachable overflow or panic, or a checker bug that lets such a kernel pass `./check.sh`.
- **Medium:** A request that fits the available balance but waits, or a retry delay later than necessary.
- **Low:** Documentation mismatches; crashes of the example host on malformed input.

## Useful proof-of-concept types

- A Rust test that includes the contract-stripped kernel (`include!("build/limiter.rs")`, produced by `./compile.sh` or `./check.sh`) and asserts on a concrete input tuple.
- A stdin transcript for the example host (`build/replay CAPACITY < requests`) and the output line that violates the README.
- A Z3 model: a satisfying assignment for the negation of a property in `proof/verify.py`, or a property that is missing and the model that breaks it.
- A deliberately broken kernel that `./check.sh` still accepts (a missing case in `tests/mutations.py`). This demonstrates a checker soundness gap.

Run the suite offline with `docker build -f .oss-scanner/Dockerfile -t oss-rattle-rate-limiter . && docker run --rm --network none oss-rattle-rate-limiter`.
