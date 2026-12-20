"""Orakel: wahres Optimum je Instanz als reiner Vergleichswert ([K13]).

Quellen in Rangfolge:
1. zertifiziertes Referenzintervall (cap101–104, rational nachgeprüft, B6.8)
2. gespeicherte Lösung des vollständigen Modells (`daten/orakel.json`),
   erzeugt mit `python -m bdd3_cfls.cli orakel <instanz>`
Ohne Quelle ist das Orakel `unbekannt`. Es beeinflusst weder Cuts noch Stopp
des Algorithmus; es wird nur in summary.json und in der Ausgabe ausgewertet.

Lücken in Prozent des Optimums (wie Paper, Tabelle 1/4):
    gap_lb = 100 * (opt - LB) / opt        gap_ub = 100 * (UB - opt) / opt
Ist nur ein Intervall [unten, oben] für opt bekannt, wird jede Lücke als
Intervall ausgegeben; ein Einzelwert nur, wenn beide Enden gleich runden.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .data import DATA_DIR, Instance, load_reference
from .models import apply_common_params, start_env
from .reference import _display
from .results import Config, eps_val

ORAKEL_FILE = DATA_DIR / "orakel.json"


def orakel_datei() -> Path:
    """Orakeldatei; der Miniaturlauf der Pipeline (P0.5 Schritt 9) setzt BDD3_ORAKEL_DATEI auf eine eigene Datei."""
    import os
    return Path(os.environ.get("BDD3_ORAKEL_DATEI", str(ORAKEL_FILE)))


# ---------------------------------------------------------------------------
# Datenobjekt: Status, Intervall für das Optimum, Herkunft.
#   zertifiziert     rationales Referenzintervall (Breite < 1e-9)
#   solver_optimal   Gesamtmodell mit MIPGap 0 gelöst: [ObjBound, ObjVal]
#   solver_schranken Gesamtmodell im Zeitlimit: nur [ObjBound, ObjVal]
#   unbekannt        keine Quelle
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Orakel:
    instance_id: str
    status: str
    lower: float | None
    upper: float | None
    source: str
    y: tuple | None = None

    @property
    def value(self) -> float | None:
        """Optimalwert als Einzelzahl, nur wenn er nachgewiesen ist."""
        return self.upper if self.status in ("zertifiziert", "solver_optimal") else None


def unknown(instance_id: str) -> Orakel:
    return Orakel(instance_id, "unbekannt", None, None, "keine Quelle")


# ---------------------------------------------------------------------------
# Laden: Referenzzertifikat vor gespeicherter Solverlösung. Eine gespeicherte
# Lösung zählt nur, wenn ihr Modellfingerabdruck zur geladenen Instanz passt.
# ---------------------------------------------------------------------------
def load_orakel(inst: Instance, path: Path | None = None) -> Orakel:
    if inst.is_diagnostic:
        return unknown(inst.instance_id)
    ref = load_reference(inst.instance_id)
    if ref.status == "certified_interval" and inst.S == 250:     # Zertifikate gelten für die Originalinstanzen
        return Orakel(inst.instance_id, "zertifiziert", float(ref.lower), float(ref.upper),
                      ref.source, ref.y)
    path = path or orakel_datei()
    entry = _read(path).get(inst.instance_id)
    if entry is None or entry["model_sha256"] != inst.model_hash():
        return unknown(inst.instance_id)
    return Orakel(inst.instance_id, entry["status"], entry["lower"], entry["upper"],
                  f"{Path(path).name} ({entry['datum']})", tuple(entry["y"]) if entry["y"] else None)


def _read(path: Path) -> dict:
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def store_orakel(orakel: Orakel, model_hash: str, solver_info: dict, path: Path | None = None) -> bool:
    """Eintrag schreiben, aber nur, wenn das Intervall enger ist als ein vorhandenes."""
    path = path or orakel_datei()
    data = _read(path)
    old = data.get(orakel.instance_id)
    if old is not None and old["model_sha256"] == model_hash and old["lower"] is not None \
            and orakel.lower is not None and old["upper"] - old["lower"] <= orakel.upper - orakel.lower:
        return False
    data[orakel.instance_id] = {
        "status": orakel.status, "lower": orakel.lower, "upper": orakel.upper,
        "y": None if orakel.y is None else [int(v) for v in orakel.y],
        "model_sha256": model_hash, "datum": time.strftime("%Y-%m-%d %H:%M"), "solver": solver_info,
    }
    tmp = Path(path).with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return True


# ---------------------------------------------------------------------------
# Vollständiges Modell (Extensive Form) direkt mit Gurobi:
#   min f^T y + sum_s p_s sum_ij c_ij x_sij
#   sum_i x_sij >= d_sj,  sum_j x_sij <= u_i y_i,  u^T y >= D_max,
#   x_sij <= d_sj y_i     (wertgleich, da c >= 0, d >= 0; nur stärkeres LP)
# ---------------------------------------------------------------------------
def solve_extensive_form(inst: Instance, time_limit: float, threads: int = 1,
                         logfile: str = "") -> tuple[Orakel, dict]:
    if (inst.c < 0).any():
        raise ValueError("Verstärkung x <= d*y setzt c >= 0 voraus")
    n, m, S = inst.n, inst.m, inst.S
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 1 if logfile else 0)
    if logfile:
        env.setParam("LogFile", logfile)
        env.setParam("LogToConsole", 0)
    start_env(env)
    md = gp.Model("orakel", env=env)
    try:
        apply_common_params(md, Config(threads=threads, soft_mem_gb=4.0))
        md.Params.MIPGap = 0.0
        md.Params.TimeLimit = time_limit
        md.Params.Method = 2          # Wurzel-LP nur Barrier: "concurrent" kopiert das Modell (Speichergrenze bei 8 GB)
        y = md.addVars(n, vtype=GRB.BINARY, obj=inst.f.tolist(), name="y")
        md.addLConstr(gp.LinExpr(inst.u.tolist(), [y[i] for i in range(n)]), GRB.GREATER_EQUAL,
                      float(inst.D_max), name="gesamtkapazitaet")
        for s in range(S):
            x = md.addVars(n, m, lb=0.0, obj=(inst.p[s] * inst.c).ravel().tolist(), name=f"x{s}")
            d = inst.d[s]
            for j in range(m):
                md.addLConstr(gp.quicksum(x[i, j] for i in range(n)), GRB.GREATER_EQUAL, float(d[j]))
                for i in range(n):
                    if d[j] > 0:
                        md.addLConstr(x[i, j] - float(d[j]) * y[i], GRB.LESS_EQUAL, 0.0)
                    else:
                        x[i, j].UB = 0.0
            for i in range(n):
                md.addLConstr(gp.quicksum(x[i, j] for j in range(m)) - float(inst.u[i]) * y[i],
                              GRB.LESS_EQUAL, 0.0)
        md.optimize()
        info = {"gurobi_status": md.Status, "runtime": md.Runtime, "node_count": md.NodeCount,
                "threads": threads, "time_limit": time_limit,
                "gurobi": ".".join(map(str, gp.gurobi.version()))}
        if md.SolCount == 0:
            return unknown(inst.instance_id), info
        upper = float(md.ObjVal)
        lower = min(float(md.ObjBoundC), upper)      # Bound kann numerisch minimal über ObjVal liegen
        ysol = tuple(int(round(y[i].X)) for i in range(n))
        exact = md.Status == GRB.OPTIMAL and upper - lower <= eps_val(lower, upper)
        status = "solver_optimal" if exact else "solver_schranken"
        return Orakel(inst.instance_id, status, lower, upper, "Gesamtmodell (Gurobi)", ysol), info
    finally:
        md.dispose()
        env.dispose()


# ---------------------------------------------------------------------------
# Lücken zum Orakel in Prozent (Einzelwert oder Intervall).
# ---------------------------------------------------------------------------
def _gap(values: list[float]):
    lo, hi = min(values), max(values)
    single = _display(lo, hi)
    return single if single is not None else [round(lo, 4), round(hi, 4)]


def orakel_gaps(orakel: Orakel, lb: float | None, ub: float | None) -> dict:
    out = {"status": orakel.status, "quelle": orakel.source, "optimum": orakel.value,
           "intervall": None if orakel.lower is None else [orakel.lower, orakel.upper],
           "gap_lb_prozent": None, "gap_ub_prozent": None}
    if orakel.lower is None or orakel.lower <= 0:
        return out
    L, U = orakel.lower, orakel.upper
    if lb is not None and np.isfinite(lb):
        out["gap_lb_prozent"] = _gap([100 * (1 - lb / L), 100 * (1 - lb / U)])
        if lb > U + eps_val(lb, U):
            out["widerspruch"] = "LB über Orakel-Obergrenze"
    if ub is not None and np.isfinite(ub):
        out["gap_ub_prozent"] = _gap([100 * (ub / U - 1), 100 * (ub / L - 1)])
        if ub < L - eps_val(ub, L):
            out["widerspruch"] = "UB unter Orakel-Untergrenze"
    return out
