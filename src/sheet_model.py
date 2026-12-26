"""The model exactly as the workbook computes it.

This file and the workbook are the same model written twice, once in Python
and once in spreadsheet formulas. make_workbook.py writes the formulas from
the same constants, and check_workbook.py recomputes the workbook and
compares it with this file cell by cell. The two-pool simulation in
kinetics.py is the reference that this reduction is checked against.

The reduction. Potassium sits in two pools, the blood and the cells, joined
by a transfer clearance Kc. During a session the dialyser pulls from the
blood at Kdk, so the two clearances act in series on the body as a whole:

    Keff = Kdk * Kc / (Kdk + Kc)

With that one substitution the body is a single pool of volume Vtot, and each
stretch of the week is a first-order linear equation with an exact solution.
Over a week the prescription is a composition of those solutions, which is an
affine map on potassium, so the periodic steady state is the fixed point of
that map and needs no iteration at all.

GAMMA scales the transfer clearance in the reduced model. It is the single
constant that makes the reduction agree with the two-pool simulation; its
value is set in sheet_constants.json and its effect is reported in
check_workbook.py.
"""

import numpy as np

from .kinetics import DAY_PATTERN, dialyser_clearance, load_factor
from .risk import ANCHORS

GAMMA = 2.0


def gaps_of(n, hours):
    """Minutes off the machine after each session, longest last."""
    days = list(DAY_PATTERN[n]) + [DAY_PATTERN[n][0] + 7]
    return [(b - a) * 1440.0 - hours * 60.0 for a, b in zip(days[:-1], days[1:])]


def outputs(p, reg, gamma=GAMMA):
    """The four numbers the risk index needs, all in closed form."""
    n, h = reg.n, reg.hours
    gaps = gaps_of(n, h)
    t = h * 60.0

    # --- fluid --------------------------------------------------------
    _, ffac = load_factor(p, reg)
    gain = p["gain"] * ffac
    vol = gain * max(gaps)                                    # mL, worst gap
    gain_pct = vol / (p["weight"] * 1000.0) * 100.0
    ufr = vol / t / p["weight"] * 60.0                        # mL/kg/h

    # --- urea ---------------------------------------------------------
    kd = dialyser_clearance(p["koa"], p["qb"], p["qd"])
    sp = (kd + p["Kru"]) * t / p["V"]
    e = sp * t / (t + 35.0)                                   # Tattersall
    s = 1.0 - np.exp(-e)
    std = (10080.0 * s / t) / (s / e + 10080.0 / (n * t) - 1.0)
    std = std + 10080.0 * p["Kru"] / p["V"]

    # --- potassium ----------------------------------------------------
    kfac, _ = load_factor(p, reg)
    load = p["k_in"] * kfac                                   # mmol/min
    Vtot = p["k_buffer"] * p["weight"] * 0.20                 # L
    kdk = kd * p["k_clear_frac"] / 1000.0                     # L/min
    Kc = gamma * p["k_xfer"] * (p["V"] / 35000.0) / 1000.0    # L/min
    keff = kdk * Kc / (kdk + Kc)
    a = np.exp(-keff * t / Vtot)                              # survives a session
    kss = reg.bath_k + load / keff                            # session attractor

    A = a ** n
    B = np.zeros_like(a)
    for i, g in enumerate(gaps):
        B = B + (a ** (n - 1 - i)) * ((1.0 - a) * kss + load * g / Vtot)
    k = B / (1.0 - A)                                         # pre first session
    peak = np.zeros_like(k)
    for g in gaps:
        peak = np.maximum(peak, k)
        k = kss + (k - kss) * a + load * g / Vtot

    return dict(std_ktv=std, pre_k_max=peak, ufr_max=ufr, gain_max=gain_pct)


def risk(p, reg, anchors=None, gamma=GAMMA):
    from .risk import excess_risk
    return excess_risk(outputs(p, reg, gamma=gamma), anchors=anchors)
