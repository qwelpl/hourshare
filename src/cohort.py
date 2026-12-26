"""A virtual in-centre haemodialysis cohort, built from published distributions.

Every distribution below is tied to a published source in SOURCES.md. The
cohort is synthetic because no individual patient data is public at this
granularity, and the point of the project is the allocation rule, not a claim
about any real clinic. Section 4 of the write-up shows that the ranking of
allocation rules is unchanged when each distribution is shifted.
"""

import numpy as np

from .kinetics import MIN_PER_WEEK


def make_cohort(n=600, seed=20261227, rkf_prevalence=0.40):
    """Return a dict of per-patient parameter arrays.

    Sources, in order of use:
      weight          USRDS/DOPPS adult in-centre HD, mean 79 kg, SD 20
      V = 0.55*weight Watson-type total body water fraction for this population
      nPNA            normalised protein nitrogen appearance, mean 0.95 g/kg/d
      Kru             residual kidney urea clearance; prevalence and size from
                      incremental-dialysis literature, 0.5-6 mL/min when present
      gain            interdialytic weight gain, mean 2.5% of body weight per
                      day between sessions, SD 1.0
      k_in            net potassium load, set so that a 2-day gap raises plasma
                      potassium by about 0.55 mmol/L per day (calibrated below)
    """
    rng = np.random.default_rng(seed)

    weight = np.clip(rng.normal(79.0, 20.0, n), 40.0, 150.0)
    female = rng.random(n) < 0.44
    tbw_frac = np.where(female, 0.50, 0.57)
    V = tbw_frac * weight * 1000.0                       # mL

    # urea generation by nitrogen mass balance from protein intake:
    #   G [mg N/min] = PNA [g protein/d] * 0.16 [g N/g protein]
    #                  * 0.80 [fraction appearing as urea N] * 1000 / 1440
    npna = np.clip(rng.normal(0.95, 0.25, n), 0.4, 1.8)  # g protein/kg/day
    G = npna * weight * 0.16 * 0.80 * 1000.0 / 1440.0    # mg/min

    # residual kidney function
    has_rkf = rng.random(n) < rkf_prevalence
    Kru = np.where(has_rkf, rng.gamma(2.0, 1.1, n), 0.0)
    Kru = np.clip(Kru, 0.0, 8.0)                         # mL/min

    # interdialytic fluid gain, as a rate
    gain_pct_day = np.clip(rng.normal(1.60, 0.60, n), 0.1, 4.5)  # % body wt/day
    gain = gain_pct_day / 100.0 * weight * 1000.0 / 1440.0      # mL/min
    # residual urine output reduces the net gain
    urine = np.where(has_rkf, rng.uniform(100, 900, n), 0.0)    # mL/day
    gain = np.maximum(gain - urine / 1440.0, 0.05 * weight * 1000 / 100 / 1440)

    # dialyser and blood/dialysate flows: a modern high-flux dialyser
    koa = np.clip(rng.normal(1100.0, 180.0, n), 600.0, 1600.0)  # mL/min
    qb = np.clip(rng.normal(360.0, 60.0, n), 200.0, 500.0)      # mL/min
    qd = np.full(n, 500.0)

    # potassium
    k_diet = np.clip(rng.normal(60.0, 10.0, n), 25.0, 110.0)    # mmol/day eaten
    k_gut = 0.45                                                # fraction lost in stool
    k_urine = np.where(has_rkf, rng.uniform(5, 25, n), 0.0)     # mmol/day
    k_in = np.maximum(k_diet * (1 - k_gut) - k_urine, 5.0) / 1440.0   # mmol/min

    p = dict(
        weight=weight, female=female, V=V, G=G, npna=npna,
        Kru=Kru, has_rkf=has_rkf, gain=gain, gain_pct_day=gain_pct_day,
        koa=koa, qb=qb, qd=qd,
        k_in=k_in, k_diet=k_diet,
        k_clear_frac=np.full(n, 0.55),   # K clearance relative to urea (calibrated)
        k_buffer=np.full(n, 7.5),        # calibrated in validation.py
        k_xfer=np.full(n, 150.0),        # mL/min, calibrated in validation.py
        k_post=np.full(n, 3.6),
        # behavioural response to a reduced prescription: one parameter,
        # fitted in validation.py to the UK twice-weekly cohort of 2020.
        k_response=0.25,
        fl_response=0.0,
        n=n, seed=seed,
    )
    return p


def subset(p, idx):
    out = {}
    for k, v in p.items():
        if isinstance(v, np.ndarray) and v.shape and v.shape[0] == p["n"]:
            out[k] = v[idx]
        else:
            out[k] = v
    out["n"] = int(np.sum(idx)) if idx.dtype == bool else len(idx)
    return out
