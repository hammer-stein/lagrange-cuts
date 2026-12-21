"""Unabhängige Referenzrechnungen für kleine Instanzen (Abschnitt 10.1, B7.6 Punkt 2).

Bewusst ohne `bdd3_cfls.models`/`oracles`: direktes Transport-LP Q_s(y),
direktes Gesamtmodell (extensive Form) und vollständige Enumeration von Y^IP.
"""
from __future__ import annotations

import itertools

import gurobipy as gp
import numpy as np
from gurobipy import GRB


def _model(name: str) -> gp.Model:
    m = gp.Model(name)
    m.Params.OutputFlag = 0
    m.Params.Threads = 1
    m.Params.FeasibilityTol = 1e-9
    m.Params.OptimalityTol = 1e-9
    return m


def transport_value(inst, s: int, y) -> float:
    """Q_s(y) aus dem direkten Transport-LP (ohne Kopien); inf bei Unzulässigkeit."""
    n, m = inst.n, inst.m
    md = _model("transport")
    x = md.addVars(n, m, lb=0.0)
    for j in range(m):
        md.addConstr(gp.quicksum(x[i, j] for i in range(n)) >= inst.d[s, j])
    for i in range(n):
        md.addConstr(gp.quicksum(x[i, j] for j in range(m)) <= inst.u[i] * float(y[i]))
    md.setObjective(gp.quicksum(inst.c[i, j] * x[i, j] for i in range(n) for j in range(m)))
    md.optimize()
    val = md.ObjVal if md.Status == GRB.OPTIMAL else np.inf
    md.dispose()
    return val


def binary_points(inst, total_capacity: bool = True):
    """Alle y in {0,1}^n mit u^T y >= D_max (bzw. alle bei total_capacity=False)."""
    for bits in itertools.product((0, 1), repeat=inst.n):
        y = np.array(bits, dtype=float)
        if not total_capacity or inst.u @ y >= inst.D_max:
            yield y


def full_value(inst, y) -> float:
    """UB(y) = f^T y + sum_s p_s Q_s(y)."""
    return float(inst.f @ y + sum(inst.p[s] * transport_value(inst, s, y) for s in range(inst.S)))


def extensive_form(inst, total_capacity: bool = True) -> tuple[float, np.ndarray]:
    """Direktes CFL-S-Gesamtmodell mit allen Szenarien; Wahrscheinlichkeit genau einmal."""
    n, m, S = inst.n, inst.m, inst.S
    md = _model("extensive")
    md.Params.MIPGap = 0.0
    md.Params.MIPGapAbs = 0.0
    y = md.addVars(n, vtype=GRB.BINARY)
    x = md.addVars(S, n, m, lb=0.0)
    if total_capacity:
        md.addConstr(gp.quicksum(inst.u[i] * y[i] for i in range(n)) >= inst.D_max)
    for s in range(S):
        for j in range(m):
            md.addConstr(gp.quicksum(x[s, i, j] for i in range(n)) >= inst.d[s, j])
        for i in range(n):
            md.addConstr(gp.quicksum(x[s, i, j] for j in range(m)) <= inst.u[i] * y[i])
    md.setObjective(gp.quicksum(inst.f[i] * y[i] for i in range(n))
                    + gp.quicksum(inst.p[s] * inst.c[i, j] * x[s, i, j]
                                  for s in range(S) for i in range(n) for j in range(m)))
    md.optimize()
    assert md.Status == GRB.OPTIMAL
    val, ysol = md.ObjVal, np.array([round(y[i].X) for i in range(n)], dtype=float)
    md.dispose()
    return val, ysol


def enumerated_optimum(inst) -> tuple[float, np.ndarray]:
    best = (np.inf, None)
    for y in binary_points(inst):
        v = full_value(inst, y)
        if v < best[0]:
            best = (v, y)
    return best


def inner_minimum(inst, s: int, lam) -> float:
    """g_s(lambda) = min über binäre z (Enumeration) von Q_s(z) - lambda^T z."""
    return min(transport_value(inst, s, z) - float(np.asarray(lam) @ z)
               for z in binary_points(inst))
