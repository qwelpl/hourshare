"""Turning one week of kinetics into one number: an excess-risk index.

Each term is an excess log-hazard anchored to a published association, so the
index has the units of log hazard and the terms add. The index is NOT a
calibrated prediction of death. It is a ranking device: it says which of two
prescriptions leaves a patient worse off, and by roughly how much. Section 5
of the write-up shows the allocation it produces is unchanged when every
anchor is halved or doubled.

Anchors (see SOURCES.md):
  UF_HR      1.59   all-cause mortality, ultrafiltration rate >13 mL/kg/h
                    vs <=10 (HEMO Study, n=1846); risk starts rising at 10
  K_HR       1.32   mortality, pre-dialysis potassium >6.0 vs 5.0-5.5
  K_ACUTE    3.0    stand-in for an acute hyperkalaemic emergency above
                    6.5 mmol/L; the weakest anchor, varied widely in
                    sensitivity analysis
  URE_HR     2.16   hospitalisation, 3+ missed sessions vs none, after
                    Hurricane Katrina (n=386)
  FLUID_HR   1.30   mortality, interdialytic weight gain above about 4% of
                    body weight
"""

import numpy as np

ANCHORS = dict(UF_HR=1.59, UF_KNEE=10.0, UF_AT=14.5,
               K_HR=1.32, K_KNEE=6.0, K_ACUTE=3.0, K_ACUTE_KNEE=6.5,
               URE_HR=2.16, URE_TARGET=2.1,
               FLUID_HR=1.30, FLUID_KNEE=4.0, FLUID_AT=7.0)


def excess_risk(res, anchors=None, components=False):
    """Weekly excess-risk index from a simulate_week() result dict."""
    a = dict(ANCHORS)
    if anchors:
        a.update(anchors)

    uf = np.log(a["UF_HR"]) / (a["UF_AT"] - a["UF_KNEE"])
    r_uf = uf * np.maximum(0.0, res["ufr_max"] - a["UF_KNEE"])

    k = res["pre_k_max"]
    r_k = np.log(a["K_HR"]) * np.clip(k - a["K_KNEE"], 0.0, 1.0)
    r_k = r_k + np.log(a["K_ACUTE"]) * np.clip(k - a["K_ACUTE_KNEE"], 0.0, 1.5) / 1.5

    r_u = np.log(a["URE_HR"]) * np.clip(
        (a["URE_TARGET"] - res["std_ktv"]) / a["URE_TARGET"], 0.0, 1.0)

    r_f = np.log(a["FLUID_HR"]) * np.clip(
        (res["gain_max"] - a["FLUID_KNEE"]) / (a["FLUID_AT"] - a["FLUID_KNEE"]),
        0.0, 1.0)

    total = np.exp(r_uf + r_k + r_u + r_f) - 1.0
    if components:
        return total, dict(ultrafiltration=r_uf, potassium=r_k,
                           clearance=r_u, overload=r_f)
    return total
