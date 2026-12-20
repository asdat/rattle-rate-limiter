"""Require a concrete witness for each deliberate bug in a temporary copy."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import z3

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'proof'))
from verify import obligations

source = (root / 'limiter/src/lib.rt').read_text()
header, body = source.split('\n{\n')
bugs = [
    ('missing_return_or_overflow', 'now < last || ', ''),
    ('missing_return_or_overflow', 'tokens > capacity || ', ''),
    ('invalid_unchanged', 'cost == 0 || ', ''),
    ('invalid_unchanged', ' || cost > capacity', ''),
    ('admission', 'cost <= tokens', 'cost < tokens'),
    ('accounting', 'capacity - cost, now', 'capacity, now'),
    ('interval_step', 'tokens + (now - last) - cost', 'tokens + (now - last)'),
    ('wait_no_charge', 'now, 2, cost', 'last, 2, cost'),
    ('retry_early', 'cost - (tokens + (now - last))', 'cost'),
    ('retry_exact', 'cost - (tokens + (now - last))', '0'),
    ('retry_late', 'cost - (tokens + (now - last))', '1'),
    ('missing_return_or_overflow', 'now - last >= capacity - tokens', 'tokens + (now - last) >= capacity'),
    ('same_tick', 'capacity - cost, now', 'capacity - 1, now'),
    ('rollback', '(tokens, last, 0, 0)', '(tokens, now, 0, 0)'),
]
with tempfile.TemporaryDirectory() as work:
    os.chdir(work)
    Path('limiter/src').mkdir(parents=True)
    for prop, old, new in bugs:
        if body.count(old) != 1:
            raise RuntimeError(old)
        Path('limiter/src/lib.rt').write_text(header + "\n{\n" + body.replace(old, new, 1))
        subprocess.run([root / 'compile.sh'], check=True)
        s = z3.Solver()
        s.add(obligations()[prop])
        if s.check() != z3.sat:
            raise RuntimeError(f'No counterexample for {prop} after changing {old}')
        print('Detected', prop, old.strip(), '=>', new.strip() or '[removed]')
    os.chdir(root)
