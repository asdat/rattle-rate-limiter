# Rattle Rate Limiter

[![Native Rattle](https://github.com/asdat/rattle-rate-limiter/actions/workflows/native.yml/badge.svg)](https://github.com/asdat/rattle-rate-limiter/actions/workflows/native.yml)
[![Symbolic checks](https://github.com/asdat/rattle-rate-limiter/actions/workflows/check.yml/badge.svg)](https://github.com/asdat/rattle-rate-limiter/actions/workflows/check.yml)

A weighted token bucket for APIs and agent tools. A cheap lookup can cost one token and an expensive operation can cost five. The [Rattle function](limiter/src/lib.rt) returns a decision, the updated balance and the earliest retry delay.

## Try a burst

Start with ten tokens. Spend seven and immediately request five more. The second request has to wait two ticks. A retry one tick later sees four tokens and waits one more tick. At tick two it succeeds.

| Tick | Cost | Decision | Tokens left | Retry in ticks |
| ---: | ---: | --- | ---: | ---: |
| 0 | 7 | Allow | 3 | 0 |
| 0 | 5 | Wait | 3 | 2 |
| 1 | 5 | Wait | 4 | 1 |
| 2 | 5 | Allow | 0 | 0 |

Replay [two independent keys](tests/team.txt) with Rust 1.92.0 and a POSIX shell. Input lines contain a key, a logical tick and a cost. Each new key starts full at tick zero. See [the trace](tests/team.expected).

```sh
./compile.sh
rustc --edition 2024 -C overflow-checks=yes replay.rs -o build/replay
build/replay 10 < tests/team.txt
```

## Choosing a rate

The bucket earns one token per whole logical tick up to its fixed capacity. The host chooses the tick duration and the units of cost. For ten tokens per second, use 100 ms ticks from a shared monotonic epoch. A capacity of 20 allows an immediate burst of 20. This is a burst allowance plus sustained refill. A strict limit of ten requests in every sliding second would require a different policy.

```text
step(capacity, tokens, last, now, cost)
 -> (next_tokens, next_last, status, retry_ticks)
```

All fields are unsigned 64-bit integers. For valid inputs the available balance is the smaller of capacity and tokens + (now − last), computed mathematically. The implementation compares elapsed time with remaining room before adding, so even a gap of 2⁶⁴ − 1 ticks cannot overflow.

| Status | Action | State |
| --- | --- | --- |
| 0 Invalid | Reject a stale tick, balance above capacity, zero cost or cost above capacity. | Preserve both fields. The delay is zero. |
| 1 Allow | Run the operation after committing the charge. | Deduct exactly cost from the available balance and store now. |
| 2 Wait | Retry after the returned number of ticks if no other request consumes credit. | Store the refilled balance and now. No charge. |

Only status 1 authorizes execution. Zero capacity disables the bucket. A zero delay on invalid input never authorizes a retry. Check timestamp addition before scheduling. The [boundary trace](tests/limits.expected) shows a delay that exceeds the remaining clock range.

## What is verified

[Native Rattle and AnTT](.github/workflows/native.yml) check the total function and 13 postconditions, including exact charges, saturation, clock rollback and admission in both directions. On Linux with Bazelisk available as bazel, run `RATTLE_HOME=/path/to/bootstrapped/rattle ./native.sh`.

[Z3](proof/verify.py) checks 23 negated properties over all u64 inputs. The checker interprets the Rattle subset and the checked Rust MIR of the same body after contract removal. It compares both with an independent mathematical specification.

- **Interval bound.** Start at any committed state with balance B and tick T. After any number of serialized updates, accepted cost plus remaining balance is at most B + (last − T). The base case has zero spending. Each step adds at most the elapsed ticks and subtracts exactly the admitted cost. Invalid input preserves state. The proof uses unbounded integers for accumulated cost.
- **Burst bound.** From the first valid event at tick A through the last at tick B, accepted cost is at most capacity + (B − A). The first event has at most capacity available. The interval argument covers the remaining events.
- **Earliest retry.** The checker composes two executions of the MIR for the same cost and capacity. After a wait, any earlier representable retry still waits, a retry exactly on time succeeds with zero tokens left, and a later retry succeeds. This assumes no intervening consumption and a representable retry time.

[GitHub Actions](.github/workflows/check.yml) also compares 537,824 compiled cases with a [u128 reference](tests/reference.rs), runs two fixtures and requires a counterexample for each of [14 deliberate defects](tests/mutations.py). The workflow uploads MIR and SMT-LIB files and compares its output with [the transcript](VERIFICATION.txt).

Reproduce the symbolic and executable checks with Python 3.12 and Rust 1.92.0.

```sh
python3 -m venv build/venv
. build/venv/bin/activate
python3 -m pip install z3-solver==4.15.4.0
./check.sh > build/results.txt
diff -u VERIFICATION.txt build/results.txt
```

## Integration boundary

The proof covers one bucket and its serialized transitions. Bind each key to a trusted identity, use a fixed capacity and tick scale, derive costs on the server and commit updates atomically per key. A client-controlled timestamp can manufacture elapsed time. Resetting or evicting a bucket early can restore spent credit. Never wrap the clock.

The CLI is an offline example. Clock conversion, key isolation, persistent storage, concurrency and tool execution are outside the proof. Symbolic results rely on the restricted interpreters, compiler and solver.

[More Rattle projects](https://github.com/asdat/awesome-rattle) · [Apache License 2.0](LICENSE)
