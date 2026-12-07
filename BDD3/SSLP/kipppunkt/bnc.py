"""Branch & Cut ab einem Stand der Wurzel, nachgebaut nach C&L `sslpMaster.BendersBnC` (Protokoll
`kipppunkt/PROTOKOLL.md`).

Master: min pᵀθ + cᵀx mit x binär, θ frei und allen Cuts des Stands als Zeilen a·θ_s + bᵀx >= rhs (Benders- und
Lagrange-Cuts aus `Master.cuts`). An jeder ganzzahligen Lösung (Callback MIPSOL) je Szenario wie bei C&L:
- Q_s(x) exakt per Rekurs-MILP; ist θ_s < Q_s(x) − tol·(|θ_s| + 1), Integer-L-shaped-Cut
  θ_s >= Q_s(x) − (Q_s(x) − L_s)·(Σ_{j∈J1} (1 − x_j) + Σ_{j∈J0} x_j) mit L_s = −Σ_i max_j q_ij h_i^s;
- Benders-Cut aus dem Rekurs-LP bei x, wenn verletzt.
Gurobi-Einstellungen wie C&L: Heuristics = 0, LazyConstraints = 1, sonst Standard (MIPGap 1e-4), 1 Thread wie die
Wirte. tol = 1e-6 wie C&L.
"""
from __future__ import annotations

import time

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from sslp_wirte.daten import Instanz
from sslp_wirte.modell import Szenario, _lin, umgebung


def master_lp_wert(inst: Instanz, cuts: dict, n: int) -> float:
    """LP-Wert des Masters aus den ersten n Cuts (Prüfung des Stands gegen die Schranke im Verlauf)."""
    env = umgebung(1)
    md, theta, x = _master(inst, env, cuts, n, binaer=False)
    md.optimize()
    if md.Status != GRB.OPTIMAL:
        raise RuntimeError(f"Master-LP: Status {md.Status}")
    return md.ObjVal


def _master(inst: Instanz, env, cuts: dict, n: int, binaer: bool):
    md = gp.Model(env=env)
    md.ModelSense = GRB.MINIMIZE
    theta = [md.addVar(lb=-GRB.INFINITY) for _ in range(inst.S)]
    x = [md.addVar(vtype=GRB.BINARY if binaer else GRB.CONTINUOUS, lb=0.0, ub=1.0) for _ in range(inst.m)]
    md.update()
    md.setObjective(_lin(np.r_[inst.p, inst.c], theta + x), GRB.MINIMIZE)
    for k in range(n):
        s = int(cuts["s"][k])
        md.addLConstr(float(cuts["a"][k]) * theta[s] + _lin(cuts["b"][k], x), GRB.GREATER_EQUAL, float(cuts["rhs"][k]))
    md.update()
    return md, theta, x


def branch_and_cut(inst: Instanz, cuts: dict, n: int, zeitlimit: float, tol: float = 1e-6) -> dict:
    """B&C mit den ersten n Cuts; Rückgabe: Zielwert, Schranke, Lücke, Zeit (mit Aufbau), Aufbauzeit, Knoten und
    Zähler. `zeitlimit` gilt für die Lösung allein."""
    t0 = time.time()
    env = umgebung(1)
    szen = [Szenario(inst, s, env) for s in range(inst.S)]
    md, theta, x = _master(inst, env, cuts, n, binaer=True)
    lb_s = [-float(sum(inst.q[i, :].max() * inst.h[i, s] for i in range(inst.n))) for s in range(inst.S)]
    aufbau = time.time() - t0
    z = dict(inkumbent=0, lshaped=0, benders=0, rekurs=0.0, lp=0.0)

    def cb(model, where):
        if where != GRB.Callback.MIPSOL:
            return
        z["inkumbent"] += 1
        xv = np.asarray(model.cbGetSolution(x), dtype=float)
        xb = (xv > 0.5).astype(float)
        th = model.cbGetSolution(theta)
        j1 = [j for j in range(inst.m) if xb[j] > 0.5]
        j0 = [j for j in range(inst.m) if xb[j] <= 0.5]
        for s in range(inst.S):
            tr = time.time()
            q = szen[s].rekurs_exakt(xb)
            z["rekurs"] += time.time() - tr
            if th[s] < q - tol * (abs(th[s]) + 1):
                model.cbLazy(theta[s] >= q - (q - lb_s[s]) * (gp.quicksum(1 - x[j] for j in j1)
                                                               + gp.quicksum(x[j] for j in j0)))
                z["lshaped"] += 1
            tl = time.time()
            wert, const, g = szen[s].benders(xb)
            z["lp"] += time.time() - tl
            if th[s] < wert - tol * (abs(th[s]) + 1):
                model.cbLazy(theta[s] >= const + _lin(g, x))
                z["benders"] += 1

    md.Params.Heuristics = 0.0
    md.Params.LazyConstraints = 1
    md.Params.TimeLimit = zeitlimit          # nur die Lösung, ohne den Aufbau der Modelle
    md.optimize(cb)
    wert = md.ObjVal if md.SolCount else None
    schranke = md.ObjBound
    return dict(status=int(md.Status), optimal=md.Status == GRB.OPTIMAL, wert=wert, schranke=schranke,
                luecke=None if wert is None else 100 * (wert - schranke) / max(abs(wert), 1e-9),
                zeit=time.time() - t0, aufbau=aufbau, knoten=int(md.NodeCount), n_cuts=n,
                x=None if wert is None else [int(round(v)) for v in md.getAttr("X", x)], **z)
