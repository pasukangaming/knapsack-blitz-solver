# 0/1 Knapsack Blitz: Fastest Solver Wins

[![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/pasukangaming/knapsack-blitz-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/pasukangaming/knapsack-blitz-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An entry for the [make.fun bounty "0/1 Knapsack Blitz: Fastest Solver Wins"](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) — one Python 3.13 program, standard library only, that solves a batch of 0/1 knapsack instances exactly and as fast as possible.

## The solver

`solve.py` reads a batch of instances from stdin and writes one line per case holding the maximum achievable total value within the capacity. Every answer is the **exact** optimal integer value — no heuristics, no approximations.

### Input format

```
T
N W
w1 v1
w2 v2
...
```

First line `T` (number of cases), then for each case a line with `N` (item count) and `W` (capacity), followed by `N` lines of `weight value`. Input is read in one gulp and parsed with `map(int, data.split())`.

### Output format

One line per case: the maximum total value achievable with total weight at most `W`.

### Algorithm

The solver picks the fastest exact method per case, after cheap preprocessing (banking always-taken zero-weight items with positive value, dropping items heavier than the capacity or with non-positive value):

| Case | Method |
| --- | --- |
| N ≤ 40 | Meet-in-the-middle: split enumeration, right half sorted with prefix-max values, `bisect` lookup per left subset |
| Otherwise | Sparse Pareto-frontier DP: keep only states where no other state is both lighter and at least as valuable — never allocates anything proportional to W, and on typical instances it is far faster than the array DPs |
| Frontier explodes (pathological instances, e.g. value == weight) | Fall back to a weight DP (small W) or a value DP (small total value), both with C-level inner loops via `map` + builtin `max`/`min`, and finally to the uncapped frontier DP |

Edge cases handled: `N = 0`, `W = 0`, zero-weight items, huge capacities (no W-sized allocation), items heavier than `W`, duplicate items, huge values (Python ints, no overflow).

## How to run it

Requires Python 3.13 (standard library only, no dependencies).

```sh
python3 solve.py < input.txt
```

Example:

```sh
$ printf '2\n3 50\n10 60\n20 100\n30 120\n4 7\n2 3\n3 4\n4 5\n5 6\n' | python3 solve.py
220
9
```

## Tests

`test_solver.py` brute-force-verifies correctness on hundreds of random small cases (plus 13 hand-written edge cases) and benchmarks the larger regimes:

```sh
python3 test_solver.py
```

## Files

- `solve.py` — the solver (entrypoint).
- `test_solver.py` — brute-force correctness tests + benchmarks.
- `.makefun/owner.json` — the entry owner's wallet.
- `LICENSE` — MIT.
