"""The simulation reduced to formulas a spreadsheet can hold.

Nothing here is an approximation of the potassium or fluid dynamics: each
phase of the week (on the machine, or off it) is a linear system with constant
coefficients, so it has an exact solution, and a week is the composition of
those solutions. A spreadsheet can carry that composition as a row of cells,
one block per phase, which is what sheet "K kinetics" of the workbook does.

Only two things are closed-form approximations rather than exact solutions,
and both are standard published formulas with their own validation in
validation.py:

  Tattersall   equilibrated Kt/V from single-pool Kt/V, for urea rebound
  Leypoldt     weekly standardised Kt/V from equilibrated Kt/V

Symbols and units are the same as kinetics.py.
"""

import numpy as np

from .kinetics import DAY_PATTERN, dialyser_clearance


# --------------------------------------------------------------------------
# the weekly timetable
# --------------------------------------------------------------------------

def phases(reg):
    """(on_machine, minutes) for one week, starting at the first session."""
    days = list(DAY_PATTERN[reg.n]) + [DAY_PATTERN[reg.n][0] + 7]
    out = []
    for a, b in zip(days[:-1], days[1:]):
        out.append((True, reg.hours * 60.0))
        out.append((False, (b - a) * 1440.0 - reg.hours * 60.0))
    return out


def longest_gap_min(reg):
    return max(m for on, m in phases(reg) if not on)


# --------------------------------------------------------------------------
# fluid: exact, and the only thing the clinic can see on a chart
# --------------------------------------------------------------------------

def fluid(p, reg):
    """Peak interdialytic gain (% body weight) and the worst UF rate."""
    gap = longest_gap_min(reg)
    vol = p["gain"] * gap                       # mL
    gain_pct = vol / (p["weight"] * 1000.0) * 100.0
    ufr = vol / (reg.hours * 60.0) / p["weight"] * 60.0   # mL/kg/h
    return gain_pct, ufr


# --------------------------------------------------------------------------
# urea: single-pool Kt/V, Tattersall rebound, Leypoldt weekly dose
# --------------------------------------------------------------------------

def std_ktv(p, reg, t_patient=35.0):
    kd = dialyser_clearance(p["koa"], p["qb"], p["qd"])
    t = reg.hours * 60.0
    sp = (kd + p["Kru"]) * t / p["V"]
    e = sp * t / (t + t_patient)                      # Tattersall
    s = 1.0 - np.exp(-e)
    std = (10080.0 * s / t) / (s / e + 10080.0 / (reg.n * t) - 1.0)
    return std + 10080.0 * p["Kru"] / p["V"]          # residual clearance


# --------------------------------------------------------------------------
# potassium: exact solution of the two-pool system, phase by phase
# --------------------------------------------------------------------------

def _phase_step(k, kb, minutes, on, p, reg):
    """Advance the two pools exactly through one phase.

    Plasma pool  Vp [L]:   Vp k'  = load - Kdk (k - bath) + Kc (kb - k)
    Buffer pool  Vb [L]:   Vb kb' = -Kc (kb - k)

    A two by two linear system with constant coefficients. Its two eigenvalues
    come from the trace and determinant, and the solution is the equilibrium
    plus two exponentials fitted to the starting point.
    """
    Vp = p["weight"] * 1000.0 * 0.20 / 1000.0            # L
    Vb = (p["k_buffer"] - 1.0) * Vp                      # L
    Kc = p["k_xfer"] * (p["V"] / 35000.0) / 1000.0       # L/min
    kdk = (dialyser_clearance(p["koa"], p["qb"], p["qd"])
           * p["k_clear_frac"] / 1000.0) if on else 0.0 * p["V"]
    if not on:
        kdk = np.zeros_like(p["V"])
    from .kinetics import load_factor
    kfac, _ = load_factor(p, reg)
    load = p["k_in"] * kfac                              # mmol/min

    a11 = -(kdk + Kc) / Vp
    a12 = Kc / Vp
    a21 = Kc / Vb
    a22 = -Kc / Vb
    b1 = (load + kdk * reg.bath_k) / Vp
    b2 = np.zeros_like(a11)

    tr = a11 + a22
    det = a11 * a22 - a12 * a21
    disc = np.sqrt(np.maximum(tr * tr - 4.0 * det, 0.0))
    l1 = 0.5 * (tr + disc)
    l2 = 0.5 * (tr - disc)

    with np.errstate(divide="ignore", invalid="ignore"):
        # equilibrium of the phase, where it exists (it does when dialysing)
        ke = np.where(np.abs(det) > 1e-14, (a12 * b2 - a22 * b1) / det, 0.0)
        kbe = np.where(np.abs(det) > 1e-14, (a21 * b1 - a11 * b2) / det, 0.0)

    on_mask = kdk > 0
    k_out = np.empty_like(k)
    kb_out = np.empty_like(kb)

    # ---- dialysis phase: both eigenvalues negative, use the equilibrium ----
    if np.any(on_mask):
        dk = k - ke
        dkb = kb - kbe
        # split the starting offset over the two eigenvectors v = (a12, l - a11)
        v1 = l1 - a11
        v2 = l2 - a11
        den = a12 * (v1 - v2)
        c1 = (a12 * dkb - v2 * dk) / den
        c2 = dk / a12 - c1
        e1 = np.exp(np.clip(l1 * minutes, -700, 50))
        e2 = np.exp(np.clip(l2 * minutes, -700, 50))
        k_on = ke + a12 * (c1 * e1 + c2 * e2)
        kb_on = kbe + v1 * c1 * e1 + v2 * c2 * e2
        k_out = np.where(on_mask, k_on, 0.0)
        kb_out = np.where(on_mask, kb_on, 0.0)

    # ---- off the machine: no removal, so the total pool grows linearly -----
    # one eigenvalue is 0 (total potassium) and one is -(Kc/Vp + Kc/Vb)
    # Off the machine the two pools differ by d = k - kb, which obeys
    #   d' = load/Vp - Kc (1/Vp + 1/Vb) d,
    # so d relaxes to load*Vb/(Kc(Vp+Vb)) while the total pool grows linearly.
    lam = -Kc * (Vp + Vb) / (Vp * Vb)
    tot0 = Vp * k + Vb * kb
    tot = tot0 + load * minutes
    kmix = tot / (Vp + Vb)
    d0 = k - kb
    d_inf = load * Vb / (Kc * (Vp + Vb))
    e = np.exp(np.clip(lam * minutes, -700, 50))
    d = d_inf + (d0 - d_inf) * e
    k_off = kmix + Vb * d / (Vp + Vb)
    kb_off = (tot - Vp * k_off) / Vb
    k_out = np.where(on_mask, k_out, k_off)
    kb_out = np.where(on_mask, kb_out, kb_off)
    return k_out, kb_out


def k_start(p, reg):
    """A good starting guess: the plasma level at which a week of dialysis
    removes exactly a week of potassium load. The slow mode of the system is
    total body potassium, so starting both pools here makes the weekly cycle
    converge in one or two passes instead of eight."""
    from .kinetics import load_factor
    kdk = dialyser_clearance(p["koa"], p["qb"], p["qd"]) * p["k_clear_frac"] / 1000.0
    kfac, _ = load_factor(p, reg)
    return reg.bath_k + p["k_in"] * kfac * 10080.0 / (reg.n * reg.hours * 60.0 * kdk)


def potassium(p, reg, cycles=3, k0=None, extrapolate=True):
    """Peak pre-dialysis plasma potassium on the periodic steady state.

    Total body potassium is the slow mode of the system: it approaches its
    weekly cycle geometrically, so three weeks of the cycle plus Aitken's
    delta-squared extrapolation land on the periodic steady state. Without the
    extrapolation it takes about eight weeks, which is too many columns for a
    spreadsheet.
    """
    if k0 is None:
        k0 = k_start(p, reg)
    k = np.full_like(p["V"], 1.0, dtype=float) * k0
    kb = k.copy()
    hist = []
    for cyc in range(cycles):
        peak = np.zeros_like(k)
        for on, minutes in phases(reg):
            if on:
                peak = np.maximum(peak, k)
            k, kb = _phase_step(k, kb, minutes, on, p, reg)
            if not on:
                peak = np.maximum(peak, k)
        hist.append(peak.copy())
    if not extrapolate or len(hist) < 3:
        return hist[-1]
    p1, p2, p3 = hist[-3], hist[-2], hist[-1]
    d2, d1 = p3 - p2, p2 - p1
    den = d2 - d1
    out = np.where(np.abs(den) > 1e-9, p3 - d2 * d2 / np.where(np.abs(den) > 1e-9, den, 1.0), p3)
    return np.maximum(out, p3)


def summary(p, reg, cycles=3, k0=None):
    """Everything the risk index needs, with no differential equation solved."""
    gain_pct, ufr = fluid(p, reg)
    return dict(std_ktv=std_ktv(p, reg),
                pre_k_max=potassium(p, reg, cycles=cycles, k0=k0),
                ufr_max=ufr, gain_max=gain_pct)
