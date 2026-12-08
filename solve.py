#!/usr/bin/env python3
"""0/1 Knapsack Blitz — fastest exact solver.

Reads a batch of 0/1 knapsack instances from stdin:

    T
    N W
    w1 v1
    w2 v2
    ...

and writes one line per case with the maximum achievable total value
within capacity W.  Every answer is the EXACT optimal integer value.

Standard library only.  No network access.

Algorithm selection per case (exact in every branch):

  * trivial wins first: zero-weight items with positive value are always
    taken; items heavier than the capacity or with non-positive value
    are dropped; if everything that is left fits, take it all.
  * N <= 40            -> meet-in-the-middle with dominance pruning
                         (sorted right half + prefix-max values + bisect).
  * otherwise          -> sparse Pareto-frontier DP first: keep only
                         (weight, value) states where no other state is
                         both lighter and at least as valuable.  This
                         stays small on real instances and never allocates
                         anything proportional to W.  If the frontier
                         explodes on a pathological instance, fall back
                         to a weight DP (small W) or a value DP (small
                         total value), both with C-level inner loops
                         (map + builtin max/min, no Python inner loop),
                         and finally to the uncapped frontier DP.

Input is read in one gulp and parsed with map(int, ...split()) so even
large batches parse fast.
"""

import sys
from bisect import bisect_right

# Cut-offs tuned for CPython: the weight/value DP inner loop is C-level,
# so a few tens of millions of element operations stay under a second.
_MITM_MAX_N = 40
_DP_MAX_CELLS = 40_000_000
_DP_MAX_DIM = 400_000
# Frontier size at which the sparse DP gives up to the array DPs.
_SPARSE_CAP = 4000


def _preprocess(items, capacity):
    """Drop useless items, bank always-taken zero-weight value.

    Returns (kept_items, banked_value).  kept_items is a list of
    (weight, value) with 0 < weight <= capacity and value > 0.
    """
    banked = 0
    kept = []
    for w, v in items:
        if v <= 0:
            continue
        if w <= 0:
            # Zero (or negative, treated as zero) weight, positive value:
            # always take it, it costs no capacity.
            banked += v
        elif w <= capacity:
            kept.append((w, v))
    return kept, banked


def _meet_in_the_middle(items, capacity):
    """Exact solver for moderate N via split enumeration."""
    n = len(items)
    half = n // 2
    left = items[:half]
    right = items[half:]

    def subsets(part):
        sums = [(0, 0)]
        for w, v in part:
            sums += [(sw + w, sv + v) for sw, sv in sums
                     if sw + w <= capacity]
        return sums

    # Right half: sort by weight, keep only Pareto-optimal states and a
    # prefix-maximum of values so a bisect answers "best value with
    # weight <= remaining" in O(log n).
    right_sums = subsets(right)
    right_sums.sort()
    r_weights = []
    r_best = []
    best = -1
    for w, v in right_sums:
        if v > best:
            best = v
            r_weights.append(w)
            r_best.append(v)

    answer = 0
    for w, v in subsets(left):
        room = capacity - w
        i = bisect_right(r_weights, room) - 1
        if i >= 0:
            total = v + r_best[i]
            if total > answer:
                answer = total
    return answer


def _weight_dp(items, capacity):
    """Weight DP: dp[w] = best value with capacity exactly w (or less).

    Inner loop runs at C speed: the shifted array is built with
    int.__add__ via map, and the element-wise max with builtin max.
    """
    dp = [0] * (capacity + 1)
    for w, v in items:
        shifted = map(v.__add__, dp[:capacity + 1 - w])
        dp[w:] = list(map(max, dp[w:], shifted))
    return dp[capacity]


def _sparse_dp(items, capacity, cap=0):
    """Pareto-frontier DP: states sorted by weight, values strictly rising.

    Each step merges the old frontier with the frontier shifted by the
    current item, then drops dominated states.  The frontier size stays
    small on realistic instances and is bounded by the number of distinct
    useful weights, never by the capacity.

    When cap > 0 and the frontier grows past it, return None so the
    caller can fall back to a weight/value DP: a few pathological
    instances (e.g. value == weight for every item) blow the frontier up
    toward the capacity, where the array DPs are faster.
    """
    # (weight, value); strictly increasing in both coordinates.
    states = [(0, 0)]
    for w, v in items:
        shifted = [(sw + w, sv + v) for sw, sv in states
                   if sw + w <= capacity]
        if not shifted:
            continue
        merged = []
        i = j = 0
        n_old = len(states)
        n_new = len(shifted)
        # Merge two weight-sorted lists, keeping the better value on ties.
        while i < n_old or j < n_new:
            if j >= n_new or (i < n_old and states[i][0] <= shifted[j][0]):
                cand = states[i]
                i += 1
            else:
                cand = shifted[j]
                j += 1
            if merged and cand[0] == merged[-1][0]:
                if cand[1] > merged[-1][1]:
                    merged[-1] = cand
                continue
            merged.append(cand)
        # Drop dominated states: a state is dominated when a LIGHTER state
        # carries at least as much value.  Scan from the lightest up,
        # keeping a state only if its value beats every lighter state.
        pruned = []
        best = -1
        for sw, sv in merged:
            if sv > best:
                best = sv
                pruned.append((sw, sv))
        states = pruned
        if cap and len(states) > cap:
            return None
    return states[-1][1] if states else 0


def solve_case(items, capacity):
    """Exact maximum value for one knapsack instance."""
    if capacity < 0:
        return 0
    kept, banked = _preprocess(items, capacity)
    if not kept:
        return banked
    if sum(w for w, _ in kept) <= capacity:
        return banked + sum(v for _, v in kept)
    n = len(kept)
    total_value = sum(v for _, v in kept)

    if n <= _MITM_MAX_N:
        return banked + _meet_in_the_middle(kept, capacity)
    # Sparse frontier DP first: on typical instances it is far faster than
    # the array DPs (tens of ms vs seconds).  The cap aborts pathological
    # instances where the frontier explodes, and the fallbacks below take
    # over for those.
    answer = _sparse_dp(kept, capacity, cap=_SPARSE_CAP)
    if answer is not None:
        return banked + answer
    if capacity <= _DP_MAX_DIM and n * capacity <= _DP_MAX_CELLS:
        return banked + _weight_dp(kept, capacity)
    if total_value <= _DP_MAX_DIM and n * total_value <= _DP_MAX_CELLS:
        return banked + _value_dp_capped(kept, total_value, capacity)
    return banked + _sparse_dp(kept, capacity)


def _value_dp_capped(items, total_value, capacity):
    """Value DP returning the best value whose min weight fits capacity."""
    # Integer INF: int.__add__ has no float fallback when called via map,
    # so a float inf would poison the shifted array with NotImplemented.
    inf = sum(w for w, _ in items) + 1
    dp = [inf] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        shifted = map(w.__add__, dp[:total_value + 1 - v])
        dp[v:] = list(map(min, dp[v:], shifted))
    best = 0
    for val in range(total_value, -1, -1):
        if dp[val] <= capacity:
            best = val
            break
    return best


def solve() -> None:
    data = sys.stdin.buffer.read().split()
    if not data:
        return
    it = iter(map(int, data))
    t = next(it)
    out = []
    for _ in range(t):
        try:
            n = next(it)
            capacity = next(it)
        except StopIteration:
            break
        items = []
        for _ in range(n):
            try:
                w = next(it)
                v = next(it)
            except StopIteration:
                break
            items.append((w, v))
        out.append(str(solve_case(items, capacity)))
    sys.stdout.write("\n".join(out))
    if out:
        sys.stdout.write("\n")


if __name__ == "__main__":
    solve()
