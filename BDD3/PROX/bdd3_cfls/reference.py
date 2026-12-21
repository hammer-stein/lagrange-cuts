"""Referenzwerte getrennt vom Algorithmus (B6.8, Abschnitt 8.3).

* `verify_reference_certificate`: rationale Nachprüfung eines gespeicherten
  Zertifikats (cap101–104) direkt gegen die Originaldatei.
* `evaluate_reference_solution`: Referenz-Standortvektor im neuen vollständigen
  Szenariomodell bewerten (testet Daten-/Kostenmodell unabhängig von BDD).
* `reference_gaps`: Root-LB-/UB-Lücke als Intervalle; ohne Referenz `None`.
Referenzen beeinflussen weder Cuts noch Stopp des Algorithmus.
"""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import numpy as np

from .data import RAW_DIR, Instance, Reference, parse_seven_arrays
from .oracles import Workspace, evaluate_candidate
from .results import eps_val


# ---------------------------------------------------------------------------
# Rationale Nachprüfung (exakte Arithmetik, keine Gleitkommarundung).
# Untere Schranke: duales Zertifikat der unkapazitierten Erwartungswert-
# Relaxierung, sum_j max(0, alpha_j - q_ij) <= f_i mit q_ij = c_ij * mean_s d_sj.
# Obere Schranke: Referenzvektor y mit Einzelzuordnung, deren Lasten in allen
# 250 Szenarien die Kapazitäten einhalten.
# ---------------------------------------------------------------------------
def verify_reference_certificate(ref: Reference, raw_dir: Path = RAW_DIR, n_scenarios: int = 250) -> dict:
    if ref.status != "certified_interval":
        raise ValueError("nur zertifizierte Intervalle sind nachprüfbar")
    text = (Path(raw_dir) / f"{ref.instance_id}.dat").read_text(encoding="utf-8")
    f, c, _T, _W, H, _upper, A = parse_seven_arrays(text, parse_float=Fraction)
    n = len(f)
    m = len(c) // n
    F = Fraction
    u = [F(v) for v in A[0]]
    d = [[max(F(v), F(0)) for v in row[:m]] for row in H[:n_scenarios]]
    mean = [sum(row[j] for row in d) / n_scenarios for j in range(m)]
    q = [[F(c[i * m + j]) * mean[j] for j in range(m)] for i in range(n)]
    alpha = list(ref.dual_alpha)
    y, assign = list(ref.y), list(ref.assignment)

    dual_ok = all(sum(max(F(0), alpha[j] - q[i][j]) for j in range(m)) <= F(f[i]) for i in range(n))
    lower = sum(alpha)
    assign_ok = all(y[assign[j]] == 1 for j in range(m))
    loads_ok = all(sum(row[j] for j in range(m) if assign[j] == i) <= u[i] * y[i]
                   for row in d for i in range(n))
    upper = sum(F(f[i]) * y[i] for i in range(n)) + sum(q[assign[j]][j] for j in range(m))
    return {"dual_feasible": dual_ok, "lower_matches": lower == ref.lower,
            "assignment_open": assign_ok, "capacities_all_scenarios": loads_ok,
            "upper_matches": upper == ref.upper, "width": float(ref.upper - ref.lower),
            "ok": dual_ok and assign_ok and loads_ok and lower == ref.lower and upper == ref.upper}


def evaluate_reference_solution(ws: Workspace, ref: Reference) -> dict:
    """Referenzvektor mit allen Kopie-LPs bewerten; Wert muss im Intervall liegen
    (bis eps_val), da die Einzelzuordnung nur eine zulässige Transportlösung ist
    und das LP mindestens so gut ist, die Untergrenze aber gilt."""
    inst = ws.inst
    ev = evaluate_candidate(inst, ws.lp, ws.feas, np.asarray(ref.y, float), ws.time_left,
                            ws.counters, ws.model_hash)
    lo, hi = float(ref.lower), float(ref.upper)
    ok = ev.complete and lo - eps_val(ev.ub, lo) <= ev.ub <= hi + eps_val(ev.ub, hi)
    return {"complete": ev.complete, "value": ev.ub, "ref_lower": lo, "ref_upper": hi,
            "deviation_from_lower": None if ev.ub is None else ev.ub - lo, "ok": bool(ok),
            "reason": ev.reason}


# ---------------------------------------------------------------------------
# Referenzlücken (Abschnitt 8.3, B6.8 Punkt 3) als Intervalle in Prozent.
# ---------------------------------------------------------------------------
def _interval(values: list[Fraction]) -> tuple[float, float]:
    return float(min(values)), float(max(values))


def _display(lo: float, hi: float, digits: int = 4):
    """Einzelwert nur, wenn beide Intervallenden auf denselben Anzeigewert runden."""
    a, b = round(lo, digits), round(hi, digits)
    return a if a == b else None


def reference_gaps(ref: Reference, lb_root: float, ub: float) -> dict:
    if ref is None or ref.status != "certified_interval":
        return {"status": "unknown", "root_lb_gap": None, "root_ub_gap": None,
                "reason": "kein zertifiziertes Referenzintervall"}
    L, U = ref.lower, ref.upper
    out = {"status": ref.status, "source": ref.source, "ref_lower": float(L), "ref_upper": float(U)}
    if lb_root is not None and np.isfinite(lb_root):
        lb = Fraction(lb_root)
        lo, hi = _interval([100 * (1 - lb / L), 100 * (1 - lb / U)])
        out["root_lb_gap"] = {"interval": [lo, hi], "display": _display(lo, hi),
                              "label": "aus zertifiziertem Referenzintervall"}
        if lb > U + Fraction(eps_val(float(lb), float(U))):
            out["contradiction"] = "LB über Referenz-Obergrenze"
    else:
        out["root_lb_gap"] = None
    if ub is not None and np.isfinite(ub):
        ubf = Fraction(ub)
        lo, hi = _interval([100 * (ubf / U - 1), 100 * (ubf / L - 1)])
        out["root_ub_gap"] = {"interval": [lo, hi], "display": _display(lo, hi),
                              "label": "aus zertifiziertem Referenzintervall"}
        if ubf < L - Fraction(eps_val(float(ubf), float(L))):
            out["contradiction"] = "UB unter Referenz-Untergrenze"
    else:
        out["root_ub_gap"] = "keine zulässige Lösung"
    return out
