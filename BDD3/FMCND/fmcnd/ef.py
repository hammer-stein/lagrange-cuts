"""Erweiterte Form (Anhang D.1 des BDD-Papers), optional mit starken Ungleichungen x ≤ d·y (BCompose)."""
from __future__ import annotations

import time

import gurobipy as gp
from gurobipy import GRB

from .daten import Instanz


def baue_ef(I: Instanz, stark: bool = True, relax: bool = False, env=None):
    m = gp.Model(I.name + "-ef", env=env) if env else gp.Model(I.name + "-ef")
    A, K, S = I.A, I.K, I.S
    y = m.addVars(A, vtype=GRB.CONTINUOUS if relax else GRB.BINARY, ub=1.0, name="y")
    x = m.addVars(S, A, K, lb=0.0, name="x")
    m.setObjective(gp.quicksum(I.fixkosten[a] * y[a] for a in range(A)) + gp.quicksum(
        I.p[s] * I.flusskosten[a] * x[s, a, k] for s in range(S) for a in range(A) for k in range(K)),
        GRB.MINIMIZE)
    aus = [[a for a in range(A) if I.fuss[a] == i] for i in range(I.n_knoten)]
    ein = [[a for a in range(A) if I.kopf[a] == i] for i in range(I.n_knoten)]
    for s in range(S):
        for k in range(K):
            for i in range(I.n_knoten):
                rhs = I.d[s, k] if i == I.ursprung[k] else (-I.d[s, k] if i == I.ziel[k] else 0.0)
                m.addConstr(gp.quicksum(x[s, a, k] for a in aus[i])
                            - gp.quicksum(x[s, a, k] for a in ein[i]) == rhs)
        for a in range(A):
            m.addConstr(gp.quicksum(x[s, a, k] for k in range(K)) <= I.kapazitaet[a] * y[a])
            if stark:
                for k in range(K):
                    m.addConstr(x[s, a, k] <= I.d[s, k] * y[a])
    m._y = y
    return m


def loese_ef(I: Instanz, zeit: float = 600, stark: bool = True, threads: int = 1,
             relax: bool = False, log: bool = False) -> dict:
    m = baue_ef(I, stark=stark, relax=relax)
    m.Params.OutputFlag = int(log)
    m.Params.TimeLimit = zeit
    m.Params.Threads = threads
    m.Params.MIPGap = 1e-4
    t0 = time.time()
    m.optimize()
    erg = {"name": I.name, "stark": stark, "relax": relax, "status": m.Status,
           "zeit": time.time() - t0, "A": I.A, "K": I.K, "S": I.S}
    if m.SolCount:
        erg["ObjVal"] = m.ObjVal
        erg["y"] = [int(round(v)) for v in (m._y[a].X for a in range(I.A))] if not relax else None
    erg["ObjBnd"] = m.ObjVal if relax and m.SolCount else getattr(m, "ObjBound", None)
    if not relax:
        erg["Nodes"] = m.NodeCount
    return erg
