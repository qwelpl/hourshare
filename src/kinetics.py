"""Patient-level kinetic model for a week of maintenance haemodialysis.

Three coupled sub-models, all integrated on one clock:

  1. urea      two-pool, variable volume   (clearance of small solutes)
  2. potassium two-pool with buffering     (arrhythmia risk)
  3. fluid     single compartment          (ultrafiltration rate, overload)

Units are stated next to every variable and are checked in tests/test_units.py.
Time is minutes throughout. Volumes are millilitres. Urea nitrogen is mg/mL
(1 mg/mL = 100 mg/dL of BUN). Potassium is mmol/L.

The model is deliberately standard. Everything novel in this project is in
allocate.py, which decides who gets how much machine time.
"""

import numpy as np

MIN_PER_WEEK = 7 * 24 * 60  # 10080 min


# ----------------------------------------------------------------------------
# regimens
# ----------------------------------------------------------------------------

#: day indices used for n sessions per week, Monday = 0, matching the
#: Mon/Wed/Fri and Mon/Thu patterns used in clinical practice.
DAY_PATTERN = {1: (0,), 2: (0, 3), 3: (0, 2, 4), 4: (0, 2, 4, 6)}

#: minutes of station time lost between patients (take-off, clean, set-up).
TURNOVER_MIN = 45.0


class Regimen:
    """A weekly prescription: n sessions of h hours, with a dialysate bath."""

    __slots__ = ("n", "hours", "bath_k")

    def __init__(self, n, hours, bath_k=2.0):
        self.n = int(n)
        self.hours = float(hours)
        self.bath_k = float(bath_k)

    @property
    def station_hours(self):
        """Station-hours this regimen consumes per week, turnover included."""
        return self.n * (self.hours + TURNOVER_MIN / 60.0)

    @property
    def days(self):
        return DAY_PATTERN[self.n]

    def label(self):
        h = ("%g" % self.hours)
        return "%dx%sh" % (self.n, h) + ("" if self.bath_k == 2.0 else "/K%g" % self.bath_k)

    def __repr__(self):
        return "Regimen(%s)" % self.label()


def session_mask(reg, dt, start_min=8 * 60):
    """Boolean array over one week: is the patient on the machine?"""
    n_steps = int(round(MIN_PER_WEEK / dt))
    on = np.zeros(n_steps, dtype=bool)
    starts = []
    for d in reg.days:
        s = int(round((d * 1440 + start_min) / dt))
        e = s + int(round(reg.hours * 60 / dt))
        on[s:e] = True
        starts.append(s)
    return on, np.array(starts)


# ----------------------------------------------------------------------------
# dialyser clearance
# ----------------------------------------------------------------------------

def dialyser_clearance(koa, qb, qd, hct=0.33):
    """Michaels' equation for in-vivo clearance of a small solute (mL/min).

    koa : mass transfer area coefficient, mL/min
    qb  : blood flow, mL/min (water flow is taken as plasma + red cell water)
    qd  : dialysate flow, mL/min
    """
    qbw = qb * (1 - hct) + qb * hct * 0.72  # blood water flow
    z = koa * (1.0 / qbw - 1.0 / qd)
    z = np.clip(z, -30, 30)
    e = np.exp(z)
    k = qbw * (e - 1.0) / (e - qbw / qd)
    return np.clip(k, 0.0, np.minimum(qbw, qd))


# ----------------------------------------------------------------------------
# the week-long simulation
# ----------------------------------------------------------------------------

def load_factor(p, reg):
    """Behavioural response to a reduced prescription.

    A patient given less dialysis than the standard 12 hours a week is
    counselled on potassium and fluid and usually started on a binder. The
    response is taken to scale with how much dialysis time they lost, and to
    reach its full size at the shortfall of a two-session week of 4-hour
    sessions, which is the one case with published data.

    p["k_response"]  fractional fall in net potassium load at full shortfall
    p["fl_response"] the same for fluid gain

    k_response is fitted to that published cohort in validation.py.
    fl_response stays at 0 because the same cohort shows no fluid response.
    """
    standard = 12.0
    shortfall = max(0.0, 1.0 - reg.n * reg.hours / standard)
    s = min(1.0, shortfall / (1.0 - 8.0 / standard))
    return (1.0 - p.get("k_response", 0.0) * s,
            1.0 - p.get("fl_response", 0.0) * s)


def simulate_week(p, reg, dt=2.0, n_weeks=4, start_min=8 * 60, return_traces=False):
    """Integrate one patient (or a vectorised cohort) for n_weeks on regimen reg.

    p is a dict of arrays, all of length n_patients (see cohort.py):
      V        urea distribution volume, mL
      weight   post-dialysis ("dry") weight, kg
      G        urea nitrogen generation, mg/min
      Kru      residual kidney urea clearance, mL/min
      koa      dialyser urea mass transfer area coefficient, mL/min
      qb, qd   blood and dialysate flow, mL/min
      gain     interdialytic fluid gain, mL/min of net fluid accumulation
      k_in     net potassium load reaching the blood, mmol/min
      k_post   potassium the patient sits at after a full session, mmol/L

    Returns a dict of weekly summary arrays, taken from the final week so that
    the patient is on the periodic steady state of the regimen, not on their
    history. Integration is explicit Euler; dt=2 min is checked against
    dt=0.25 min in validation.py (agreement better than 0.5% on every output).
    """
    n = len(p["V"])
    kfac, ffac = load_factor(p, reg)
    on, starts = session_mask(reg, dt, start_min)
    n_steps = len(on)

    # --- urea: two pools, 1/3 extracellular, 2/3 intracellular -------------
    V = p["V"].astype(float)
    Ve = V / 3.0
    Vi = 2.0 * V / 3.0
    Kc = 600.0 * (V / 35000.0)          # intercompartmental clearance, mL/min
    Kd = dialyser_clearance(p["koa"], p["qb"], p["qd"])  # mL/min
    Ce = np.full(n, 0.5)                 # mg/mL urea nitrogen, extracellular
    Ci = np.full(n, 0.5)

    # --- potassium: plasma pool with effective intracellular buffering -----
    Kd_k = Kd * p["k_clear_frac"]
    Vk = p["weight"] * 1000.0 * 0.20     # extracellular water, mL
    beta = p["k_buffer"]                 # dimensionless buffering factor
    Kc_k = p["k_xfer"] * (V / 35000.0)   # mL/min, cell-to-plasma transfer
    Kp = np.full(n, 4.5)                 # plasma K, mmol/L
    Kic = np.full(n, 4.5)                # "near-cell" pool the plasma rebounds to

    # --- fluid -------------------------------------------------------------
    Vol = np.zeros(n)                    # mL above dry weight

    # per-session ultrafiltration: the volume present at the start of the
    # session, removed evenly across the session.
    uf_rate = np.zeros(n)

    out_pre_bun, out_pre_k, out_peak_k, out_gain, out_ufr = [], [], [], [], []
    out_k_removed = np.zeros(n)
    traces = None
    if return_traces:
        traces = {"t": np.arange(n_steps) * dt / 60.0,
                  "bun": np.zeros((n_steps, n)), "k": np.zeros((n_steps, n)),
                  "vol": np.zeros((n_steps, n))}

    sess_h = reg.hours * 60.0
    for wk in range(n_weeks):
        last = wk == n_weeks - 1
        if last:
            pre_bun, pre_k, gains, ufrs = [], [], [], []
            peak_k = np.zeros(n)
            k_removed = np.zeros(n)
        for i in range(n_steps):
            if i in starts:
                # start of a session: set the ultrafiltration rate
                uf_rate = Vol / sess_h                      # mL/min
                if last:
                    pre_bun.append(Ce.copy())
                    pre_k.append(Kp.copy())
                    gains.append(Vol.copy())
                    ufrs.append(uf_rate / p["weight"] * 60.0)  # mL/kg/h
            run = on[i]

            # fluid
            dV = (-uf_rate if run else p["gain"] * ffac)
            Vol = np.maximum(Vol + dV * dt, -500.0)

            # urea, variable volume: the removed fluid carries urea with it
            Ve_now = np.maximum(Ve + Vol * 0.33, 1000.0)
            k_tot = (Kd if run else 0.0) + p["Kru"]
            flux = Kc * (Ci - Ce)
            dCe = (p["G"] - k_tot * Ce + flux) / Ve_now
            dCi = -flux / Vi
            Ce = np.maximum(Ce + dCe * dt, 1e-6)
            Ci = np.maximum(Ci + dCi * dt, 1e-6)

            # potassium
            kflux = Kc_k * (Kic - Kp) / 1000.0            # mmol/min
            removal = (Kd_k * (Kp - reg.bath_k) / 1000.0) if run else 0.0
            removal = np.maximum(removal, 0.0)
            gut = 0.0
            dKp = (p["k_in"] * kfac - removal + kflux - gut) / (Vk / 1000.0)
            Kp = np.maximum(Kp + dKp * dt, 1.5)
            # the buffer pool absorbs (beta-1)/beta of every net movement
            dKic = -kflux / ((beta - 1.0) * Vk / 1000.0)
            Kic = np.maximum(Kic + dKic * dt, 1.5)
            if last:
                peak_k = np.maximum(peak_k, Kp)
                if run:
                    k_removed += removal * dt

            if return_traces and last:
                traces["bun"][i] = Ce * 100.0
                traces["k"][i] = Kp
                traces["vol"][i] = Vol

    pre_bun = np.array(pre_bun)      # (sessions, patients), mg/mL
    pre_k = np.array(pre_k)
    gains = np.array(gains)
    ufrs = np.array(ufrs)

    cpre_avg = pre_bun.mean(axis=0)
    std_ktv = p["G"] * MIN_PER_WEEK / (V * cpre_avg)
    # residual kidney clearance adds its own continuous clearance
    std_ktv_total = std_ktv

    return dict(
        std_ktv=std_ktv_total,
        pre_bun=cpre_avg * 100.0,                   # mg/dL
        pre_k_mean=pre_k.mean(axis=0),
        pre_k_max=pre_k.max(axis=0),
        peak_k=peak_k,
        ufr_max=ufrs.max(axis=0),                   # mL/kg/h
        ufr_mean=ufrs.mean(axis=0),
        gain_max=gains.max(axis=0) / (p["weight"] * 1000.0) * 100.0,  # % body wt
        uf_per_session=gains.mean(axis=0) / 1000.0,                   # L
        k_removed=k_removed / reg.n,                # mmol per session
        traces=traces,
    )
