"""Choosing who gets how much machine time.

The clinic has B station-hours for the week. Each patient i must be given
exactly one regimen j from a menu, costing c_j station-hours and leaving them
with risk R_ij. Minimise total risk subject to the budget:

    min  sum_i sum_j R_ij x_ij
    s.t. sum_i sum_j c_j x_ij <= B,  sum_j x_ij = 1,  x_ij in {0,1}

This is the multiple-choice knapsack problem. It is NP-hard in general, but
here it is solved to a provable gap in two ways:

  lagrangian()  relaxes the budget with a price lambda on station-hours and
                solves by bisection on lambda. Each patient then takes the
                regimen minimising R_ij + lambda*c_j. Weak duality gives a
                lower bound, so the optimality gap is computed, not assumed.

  exact_dp()    dynamic programming on a discretised budget, which returns the
                true optimum. Used on sub-cohorts to confirm the gap above.

The Lagrangian solution is also the clinically useful one: lambda is the price
of a station-hour, in excess-risk units, and the regimen each patient takes is
a simple function of their own numbers and that one price.
"""

import numpy as np


def risk_matrix(p, menu, simulate, risk_fn, **sim_kw):
    """R[i, j]: risk of patient i on regimen j. One simulation per regimen."""
    R = np.zeros((p["n"], len(menu)))
    for j, reg in enumerate(menu):
        R[:, j] = risk_fn(simulate(p, reg, **sim_kw))
    return R


def costs(menu):
    return np.array([reg.station_hours for reg in menu])


def lagrangian(R, c, budget, tol=1e-9, iters=200):
    """Minimise total risk subject to a budget, by pricing station-hours.

    Returns dict with the chosen regimen per patient, the price lambda, the
    primal objective, the dual lower bound and the gap.
    """
    n = R.shape[0]

    def choose(lam):
        j = np.argmin(R + lam * c[None, :], axis=1)
        return j

    # If the cheapest-for-everyone plan still breaks the budget, nothing fits.
    if c.min() * n > budget + 1e-9:
        j = choose(1e9)
        return dict(choice=j, lam=np.inf, total=R[np.arange(n), j].sum(),
                    cost=c[j].sum(), bound=np.nan, gap=np.nan, feasible=False)

    lo, hi = 0.0, 1.0
    while c[choose(hi)].sum() > budget:
        hi *= 2.0
        if hi > 1e9:
            break
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if c[choose(mid)].sum() > budget:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    lam = hi
    j = choose(lam)
    used = c[j].sum()

    # Spend the slack: repeatedly upgrade the patient with the best risk
    # reduction per extra station-hour that still fits. This closes most of
    # the integrality gap and never breaks the budget.
    j = _spend_slack(R, c, j, budget)
    used = c[j].sum()

    # dual lower bound at lam: min_x [R + lam c] - lam*B
    bound = (R + lam * c[None, :]).min(axis=1).sum() - lam * budget
    total = R[np.arange(n), j].sum()
    return dict(choice=j, lam=lam, total=total, cost=used, bound=bound,
                gap=total - bound, feasible=True)


def _spend_slack(R, c, j, budget, max_steps=100000):
    j = j.copy()
    n = len(j)
    rows = np.arange(n)
    for _ in range(max_steps):
        slack = budget - c[j].sum()
        if slack <= 1e-9:
            break
        extra = c[None, :] - c[j][:, None]          # (n, m) added hours
        gainv = R[rows, j][:, None] - R             # (n, m) risk removed
        ok = (extra > 1e-9) & (extra <= slack + 1e-9) & (gainv > 1e-12)
        if not ok.any():
            break
        ratio = np.where(ok, gainv / np.maximum(extra, 1e-9), -np.inf)
        i, k = np.unravel_index(np.argmax(ratio), ratio.shape)
        j[i] = k
    return j


def exact_dp(R, c, budget, grid=0.25):
    """Exact optimum by dynamic programming on a discretised budget."""
    n, m = R.shape
    cu = np.round(c / grid).astype(int)
    B = int(np.floor(budget / grid + 1e-9))
    INF = np.inf
    dp = np.full(B + 1, INF)
    dp[0] = 0.0
    keep = np.zeros((n, B + 1), dtype=np.int8)
    for i in range(n):
        nxt = np.full(B + 1, INF)
        pick = np.zeros(B + 1, dtype=np.int8)
        for jj in range(m):
            cost = cu[jj]
            if cost > B:
                continue
            cand = np.full(B + 1, INF)
            cand[cost:] = dp[: B + 1 - cost] + R[i, jj]
            better = cand < nxt
            nxt = np.where(better, cand, nxt)
            pick[better] = jj
        dp = nxt
        keep[i] = pick
    b = int(np.argmin(dp))
    total = dp[b]
    choice = np.zeros(n, dtype=int)
    for i in range(n - 1, -1, -1):
        jj = keep[i, b]
        choice[i] = jj
        b -= cu[jj]
    return dict(choice=choice, total=total, cost=c[choice].sum())


# --------------------------------------------------------------------------
# baselines: the rules that clinics and guidance documents actually use
# --------------------------------------------------------------------------

def best_uniform(R, c, budget):
    """The best single regimen given to everybody, the strongest baseline."""
    n = R.shape[0]
    feas = np.where(c * n <= budget + 1e-9)[0]
    if len(feas) == 0:
        return None
    tot = R[:, feas].sum(axis=0)
    j = feas[int(np.argmin(tot))]
    return dict(choice=np.full(n, j), total=R[:, j].sum(), cost=c[j] * n,
                regimen_index=int(j))


def rule_rkf_first(R, c, budget, p, menu):
    """A plausible clinical shortcut: cut the people who still pass urine.

    Everyone starts on the best uniform regimen that the budget allows if it
    were shared equally; patients with residual kidney function are then
    stepped down, largest residual clearance first, until the budget is met.
    """
    n = R.shape[0]
    order_full = np.argsort(-p["Kru"])
    j = np.full(n, int(np.argmax(c)))        # start everyone at the top
    step = np.argsort(c)                      # cheaper regimens, in order
    k = 0
    while c[j].sum() > budget and k < n * len(menu):
        i = order_full[k % n]
        cur = int(np.where(step == j[i])[0][0])
        if cur > 0:
            j[i] = step[cur - 1]
        k += 1
        if k % n == 0 and c[j].sum() > budget:
            continue
    return dict(choice=j, total=R[np.arange(n), j].sum(), cost=c[j].sum())


def lottery(R, c, budget, seed=0):
    """Random assignment that respects the budget: the fairness-only rule."""
    rng = np.random.default_rng(seed)
    n = R.shape[0]
    j = np.full(n, int(np.argmin(c)))
    order = rng.permutation(n)
    step = np.argsort(c)
    for i in order:
        for s in step[::-1]:
            trial = j.copy()
            trial[i] = s
            if c[trial].sum() <= budget:
                j = trial
                break
    return dict(choice=j, total=R[np.arange(n), j].sum(), cost=c[j].sum())


# --------------------------------------------------------------------------
# fairness: a floor under every patient, then spend what is left
# --------------------------------------------------------------------------

def min_budget_for_cap(R, c, cap):
    """Cheapest total cost that keeps every patient's risk at or below cap.

    Returns (budget, feasible). Infeasible if some patient cannot reach cap on
    any regimen in the menu, in which case that patient takes their own best.
    """
    ok = R <= cap + 1e-12
    cost = np.where(ok, c[None, :], np.inf)
    best = cost.min(axis=1)
    short = ~np.isfinite(best)
    if short.any():
        best = best.copy()
        best[short] = c[np.argmin(R[short], axis=1)]
    return float(best.sum()), bool(~short.any())


def floor_then_optimise(R, c, budget, cap):
    """Guarantee every patient risk <= cap if the budget allows, then minimise
    total risk with whatever station-hours remain."""
    n = R.shape[0]
    ok = R <= cap + 1e-12
    none_ok = ~ok.any(axis=1)
    if none_ok.any():
        ok[none_ok] = False
        ok[none_ok, np.argmin(R[none_ok], axis=1)] = True
    Rm = np.where(ok, R, np.inf)
    need, _ = min_budget_for_cap(R, c, cap)
    if need > budget + 1e-9:
        return None                      # the floor itself does not fit
    out = lagrangian(np.where(np.isfinite(Rm), Rm, 1e6), c, budget)
    j = out["choice"]
    # repair any patient the big-M pushed outside the floor
    bad = ~ok[np.arange(n), j]
    if bad.any():
        for i in np.where(bad)[0]:
            cand = np.where(ok[i])[0]
            j[i] = cand[np.argmin(c[cand])]
        j = _spend_slack(np.where(ok, R, np.inf), c, j, budget)
    out["choice"] = j
    out["total"] = R[np.arange(n), j].sum()
    out["cost"] = c[j].sum()
    out["max_risk"] = R[np.arange(n), j].max()
    out["cap"] = cap
    return out


def minimax(R, c, budget, lo=0.0, hi=None, iters=60):
    """Smallest achievable worst-patient risk within the budget (bisection)."""
    if hi is None:
        hi = float(R.max())
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        need, _ = min_budget_for_cap(R, c, mid)
        if need <= budget + 1e-9:
            hi = mid
        else:
            lo = mid
    sol = floor_then_optimise(R, c, budget, hi)
    if sol is not None:
        sol["cap"] = hi
    return sol
