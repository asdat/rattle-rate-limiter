"""Refute counterexamples using unbounded integers for the specification."""
from pathlib import Path
import z3 as z
from mir import MAX, interpret
from source import evaluate

args = z.Ints('capacity tokens last now cost')
capacity, tokens, last, now, cost = args
domain = z.And(*[z.And(0 <= x, x <= MAX) for x in args])
valid = z.And(tokens <= capacity, last <= now, 1 <= cost, cost <= capacity)
raw = tokens + now - last
available = z.If(raw <= capacity, raw, capacity)
allow = z.And(valid, available >= cost)
wait = z.And(valid, available < cost)
expected = (z.If(valid, available - z.If(allow, cost, 0), tokens),
            z.If(valid, now, last),
            z.If(allow, 1, z.If(wait, 2, 0)),
            z.If(wait, cost - available, 0))


def same(xs, ys):
    return z.And(*[x == y for x, y in zip(xs, ys, strict=True)])


# Ghost variables used only in the induction argument. Cumulative cost can
# exceed one machine word. The interval may start at any committed state.
initial, start, used = z.Ints('initial start used')


def invariant(balance, tick, paid):
    return z.And(0 <= initial, initial <= capacity, 0 <= start, start <= tick,
                 0 <= balance, balance <= capacity, paid >= 0,
                 paid + balance <= initial + tick - start)


def properties(out):
    left, tick, status, delay = out
    paid = z.If(status == 1, cost, 0)
    return {
        'exact_transition': same(out, expected),
        'admission': (status == 1) == allow,
        'throttle': (status == 2) == wait,
        'invalid_unchanged': z.Implies(z.Not(valid), same(out, (tokens, last, 0, 0))),
        'rollback': z.Implies(now < last, same(out, (tokens, last, 0, 0))),
        'monotone': tick >= last,
        'capacity': z.Implies(tokens <= capacity, left <= capacity),
        'burst': z.Implies(status == 1, left + cost <= capacity),
        'accounting': z.Implies(valid, left + paid == available),
        'same_tick': z.Implies(now == last, left + paid == tokens),
        'wait_no_charge': z.Implies(wait, z.And(left == available, tick == now)),
        'delay': z.If(wait, z.And(delay > 0, delay + left == cost), delay == 0),
        'ranges': z.And(*[z.And(0 <= v, v <= MAX) for v in out], status <= 2),
        'interval_step': z.Implies(invariant(tokens, last, used), invariant(left, tick, used + paid)),
        # The first valid event in a time window starts the weaker burst bound.
        'window_start': z.Implies(valid, z.And(tick == now, left + paid <= capacity)),
    }


def obligations():
    direct, unsafe = evaluate(Path('limiter/src/lib.rt').read_text(), args, 4)
    paths, risk = interpret('limiter', args, 4)
    cases = {'source_contracts': [unsafe], 'missing_return_or_overflow': [risk]}
    cases['interval_base'] = [z.And(tokens <= capacity, initial == tokens, start == last,
                                    z.Not(invariant(tokens, last, 0)))]
    for path, output in paths:
        claims = properties(output)
        claims['source_equals_mir'] = same(output, direct)
        for key, claim in claims.items():
            cases.setdefault(key, []).append(z.And(path, z.Not(claim)))

    # Compose two actual MIR executions. Quantify over every representable
    # retry timestamp, including when now + delay would exceed u64::MAX.
    later = z.Int('later')
    for path, (left, tick, status, delay) in paths:
        if z.is_false(z.simplify(status == 2)):
            continue
        repl = ((tokens, left), (last, tick), (now, later))
        enabled = z.And(path, status == 2, later >= now, later <= MAX)
        cases.setdefault('retry_total', []).append(z.And(enabled, z.substitute(risk, *repl)))
        for branch, second in paths:
            retry = z.And(enabled, z.substitute(branch, *repl))
            state = tuple(z.substitute(x, *repl) for x in second)
            elapsed = later - now
            cases.setdefault('retry_early', []).append(z.And(retry, elapsed < delay,
                z.Not(same(state, (left + elapsed, later, 2, delay - elapsed)))))
            cases.setdefault('retry_exact', []).append(z.And(retry, elapsed == delay,
                z.Not(same(state, (0, later, 1, 0)))))
            cases.setdefault('retry_late', []).append(z.And(retry, elapsed > delay, state[2] != 1))
    return {key: z.And(domain, z.Or(*bad)) for key, bad in cases.items()}


if __name__ == '__main__':
    for name, formula in obligations().items():
        solver = z.Solver()
        solver.add(formula)
        Path('build', name + '.smt2').write_text(solver.to_smt2())
        answer = solver.check()
        if answer != z.unsat:
            raise SystemExit(f'{name}: {solver.model() if answer == z.sat else solver.reason_unknown()}')
        print(name, 'UNSAT')
