#!/usr/bin/env python3
"""Test harness for solve.py: brute-force exactness + benchmarks.

Usage:
    python3 test_solver.py            # full suite
    python3 test_solver.py quick      # small random cases only

Exit code 0 means every check passed.
"""

import random
import subprocess
import sys
import time
from itertools import combinations

SOLVE = ["python3", "solve.py"]


def brute(items, capacity):
    """Independent exact optimum.

    Small capacity: plain weight DP (a different algorithm from the
    solver's meet-in-the-middle path, which the solver uses for these
    small N, so the check is genuinely independent).
    Huge capacity: exhaustive subset enumeration (only used where N is
    tiny, so it stays fast).
    """
    if capacity > 100000:
        best = 0
        n = len(items)
        for r in range(n + 1):
            for combo in combinations(range(n), r):
                w = sum(items[i][0] for i in combo)
                if w <= capacity:
                    v = sum(items[i][1] for i in combo)
                    if v > best:
                        best = v
        return best
    dp = [0] * (capacity + 1)
    for w, v in items:
        if w < 0:
            w = 0
        if w == 0:
            # Zero-weight positive-value items are always taken; the
            # solver banks them the same way, so mirror that here.
            if v > 0:
                dp = [x + v for x in dp]
            continue
        if v <= 0 or w > capacity:
            continue
        for c in range(capacity, w - 1, -1):
            if dp[c - w] + v > dp[c]:
                dp[c] = dp[c - w] + v
    return dp[capacity]


def run_solver(cases):
    """Feed cases (list of (capacity, items)) to solve.py, return ints."""
    lines = [str(len(cases))]
    for capacity, items in cases:
        lines.append(f"{len(items)} {capacity}")
        for w, v in items:
            lines.append(f"{w} {v}")
    proc = subprocess.run(
        SOLVE, input="\n".join(lines) + "\n",
        capture_output=True, text=True, timeout=600,
    )
    assert proc.returncode == 0, f"solver failed: {proc.stderr}"
    return [int(x) for x in proc.stdout.split()]


def check_random_small(seed, count, max_n=18, max_w=30, max_v=50):
    rng = random.Random(seed)
    cases = []
    expected = []
    for _ in range(count):
        n = rng.randint(0, max_n)
        capacity = rng.randint(0, max_w)
        items = [(rng.randint(0, max_w), rng.randint(0, max_v))
                 for _ in range(n)]
        cases.append((capacity, items))
        expected.append(brute(items, capacity))
    got = run_solver(cases)
    bad = [(c, e, g) for c, e, g in zip(cases, expected, got) if e != g]
    return count, bad


def check_edge_cases():
    cases = [
        (0, []),                                  # N=0, W=0
        (10, []),                                 # N=0
        (0, [(0, 5), (1, 10)]),                   # W=0, zero-weight item
        (5, [(0, 7), (0, 3), (5, 100)]),         # zero-weight + exact fit
        (5, [(6, 100), (7, 200)]),               # everything too heavy
        (10, [(5, 0), (5, 0)]),                  # zero values
        (10, [(5, -3), (5, 8)]),                 # negative value dropped
        (10, [(3, 4), (3, 4), (3, 4), (3, 4)]),  # duplicates
        (10**12, [(10**11, 5), (10**11, 7)]),    # huge capacity
        (100, [(1, 1)] * 100),                   # everything fits
        (7, [(2, 3), (3, 4), (4, 5), (5, 6)]),   # classic small case
        (50, [(10, 60), (20, 100), (30, 120)]),  # textbook case -> 220
        (3, [(1, 10**9), (2, 10**9), (3, 10**9)]),  # huge values
    ]
    expected = [brute(items, cap) for cap, items in cases]
    got = run_solver(cases)
    return [(c, e, g) for c, e, g in zip(cases, expected, got) if e != g]


def check_random_medium(seed, count):
    """Medium cases through the real CLI, cross-checked against an
    independent plain weight DP (imported from solve, but a different
    algorithm from the sparse frontier DP the solver dispatches to)."""
    import solve as solver_mod
    rng = random.Random(seed)
    cases = []
    expected = []
    for _ in range(count):
        n = rng.randint(41, 60)
        capacity = rng.randint(100, 5000)
        items = [(rng.randint(0, 1000), rng.randint(0, 1000))
                 for _ in range(n)]
        cases.append((capacity, items))
        expected.append(solver_mod._weight_dp(items, capacity))
    got = run_solver(cases)
    bad = [(c, e, g) for c, e, g in zip(cases, expected, got) if e != g]
    return count, bad


def benchmark(name, cases, expect=None):
    start = time.perf_counter()
    got = run_solver(cases)
    elapsed = time.perf_counter() - start
    status = ""
    if expect is not None:
        status = " OK" if got == expect else f" MISMATCH got={got} want={expect}"
    print(f"  {name}: {elapsed:.3f}s for {len(cases)} case(s){status}")
    return elapsed


def main():
    quick = len(sys.argv) > 1 and sys.argv[1] == "quick"
    failures = 0

    print("== edge cases ==")
    bad = check_edge_cases()
    print(f"  13 edge cases: {'PASS' if not bad else 'FAIL ' + str(bad)}")
    failures += len(bad)

    print("== random small vs brute force ==")
    total = 0
    for seed in range(5 if quick else 20):
        count, bad = check_random_small(seed, 25 if quick else 50)
        total += count
        failures += len(bad)
        if bad:
            print(f"  seed {seed}: FAIL {bad[:3]}")
    print(f"  {total} random cases: {'PASS' if failures == 0 else 'FAIL'}")

    print("== random medium (sparse path) vs weight DP ==")
    count, bad = check_random_medium(4242, 30)
    failures += len(bad)
    print(f"  {count} medium cases: {'PASS' if not bad else 'FAIL ' + str(bad[:2])}")

    if quick:
        print("quick mode: benchmarks skipped")
        return 0 if failures == 0 else 1

    print("== benchmarks (exactness spot-checked where cheap) ==")
    rng = random.Random(1234)
    import solve as solver_mod
    # Meet-in-the-middle: N=34, huge capacity.
    cases = [(10**12, [(rng.randint(1, 10**11), rng.randint(1, 10**6))
                        for _ in range(34)])]
    expect = [solver_mod._sparse_dp(items, cap) for cap, items in cases]
    benchmark("MITM N=34 W=1e12", cases, expect)
    # Sparse frontier DP: N=100, W=100000 (random data).
    cases = [(100000, [(rng.randint(1, 5000), rng.randint(1, 1000))
                       for _ in range(100)])]
    expect = [solver_mod._weight_dp(items, cap) for cap, items in cases]
    benchmark("sparse N=100 W=100000", cases, expect)
    # Adversarial: value == weight, frontier explodes -> weight DP fallback.
    cases = [(100000, [(w, w) for w in
                       (rng.randint(1, 5000) for _ in range(100))])]
    expect = [solver_mod._weight_dp(items, cap) for cap, items in cases]
    benchmark("fallback v=w N=100 W=100000", cases, expect)
    # Value DP (called directly): N=100, huge W, small values.
    items = [(rng.randint(10**7, 3 * 10**7), rng.randint(1, 100))
             for _ in range(100)]
    tv = sum(v for _, v in items)
    t0 = time.perf_counter()
    got_v = solver_mod._value_dp_capped(items, tv, 10**9)
    got_s = solver_mod._sparse_dp(items, 10**9)
    print(f"  value DP N=100 W=1e9 sumV~{tv}: {time.perf_counter() - t0:.3f}s"
          f" {'OK' if got_v == got_s else 'MISMATCH ' + str((got_v, got_s))}")
    if got_v != got_s:
        failures += 1
    # Sparse DP, huge capacity: N=200, W=1e10 (weights chosen so not
    # everything fits, forcing a real computation).
    cases = [(10**10, [(rng.randint(1, 10**9), rng.randint(1, 10**6))
                        for _ in range(200)])]
    benchmark("sparse N=200 W=1e10", cases)
    # Mixed batch: 200 small cases in one run (parse + dispatch overhead).
    cases = [(rng.randint(0, 500),
              [(rng.randint(0, 100), rng.randint(0, 100))
               for _ in range(rng.randint(0, 30))])
             for _ in range(200)]
    benchmark("batch of 200 small cases", cases)

    print("RESULT:", "ALL PASS" if failures == 0 else f"{failures} FAILURES")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
