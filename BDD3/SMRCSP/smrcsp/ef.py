"""Erweiterte Form (deterministisches Äquivalent) von SMRCSP, gelöst mit Gurobi-Standardeinstellungen."""
from __future__ import annotations

import time

from gurobipy import GRB, Model, quicksum

from .daten import Instanz


def baue_ef(I: Instanz) -> tuple[Model, dict]:
    m = Model("EF")
    x = {(j, t): m.addVar(vtype=GRB.BINARY, obj=I.kosten_x(j, t)) for (j, t) in I.x_index()}
    z = {(t, k): m.addVar(vtype=GRB.BINARY, obj=float(I.b[k])) for (t, k) in I.z_index()}
    for j in range(I.nJ):
        m.addConstr(quicksum(x[j, t] for t in I.fenster(j)) == 1)
    for t in range(1, I.T0 + 1):
        for k in range(I.K):
            m.addConstr(quicksum(I.r[j][k] * x[j, tau] for j in range(I.nJ) for tau in I.S(j, t)) - I.M * z[t, k] <= I.R[k])
    p = 1.0 / I.N
    for s in range(I.N):
        y = {(b, t): m.addVar(vtype=GRB.BINARY, obj=p * I.kosten_y(b, t)) for (b, t) in I.y_index()}
        u = {(t, k): m.addVar(vtype=GRB.BINARY, obj=p * float(I.b[k])) for (t, k) in I.u_index()}
        for b in range(I.nB):
            m.addConstr(quicksum(y[b, t] for t in I.fensterB(b)) == I.a[s][b])
        for t in range(I.T0 + 1, I.T + I.T0 + 1):
            for k in range(I.K):
                m.addConstr(quicksum(I.rB[b][k] * y[b, tau] for b in range(I.nB) for tau in I.SB(b, t))
                            - I.M * u[t, k]
                            + quicksum(I.r[j][k] * x[j, tau] for j in range(I.nJ) for tau in I.S(j, t)) <= I.R[k])
    m.modelSense = GRB.MINIMIZE
    m.update()
    return m, {"x": x, "z": z}


def loese_ef(I: Instanz, zeit: float, log: str | None = None) -> dict:
    t0 = time.time()
    m, v = baue_ef(I)
    tbau = time.time() - t0
    m.Params.TimeLimit = max(zeit - tbau, 1.0)
    if log:
        m.Params.LogFile = log
    m.optimize()
    obj = m.ObjVal if m.SolCount > 0 else float("inf")
    return {
        "verfahren": "ef", "status": int(m.Status), "ObjVal": obj, "ObjBnd": m.ObjBound,
        "TotalTime": time.time() - t0, "Bauzeit": tbau, "Nodes": m.NodeCount,
        "NumBinVars": m.NumBinVars, "NumConstrs": m.NumConstrs,
        "x": [jt for jt, var in v["x"].items() if m.SolCount > 0 and var.X > 0.5],
    }
