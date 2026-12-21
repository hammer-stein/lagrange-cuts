"""Gurobi-Modelle für FMCND (BDD-Paper Anhang D.1): Kopie-LP, Zulässigkeits-LP, binäres Orakel, Master.

Szenarioproblem (s fest, Kopie z der ersten Stufe y):
    min  Σ_a c_a Σ_k x_ak                       (Fixkosten f·y stehen im Master)
    Fluss    Σ_{a∈out(i)} x_ak - Σ_{a∈in(i)} x_ak = b_ik^s        Dual w_ik (frei)
    Kapazität u_a z_a - Σ_k x_ak >= 0                              Dual μ_a >= 0
    Kopie    z_a = y_a (nur LP)                                     Dual λ_a (Steigung nach y)
    0 <= x_ak <= d_k^s,  z ∈ [0,1] bzw. {0,1}
Die Schranke x_ak <= d_k^s ist gültig: Mit c >= 0 gibt es stets eine kreisfreie optimale Lösung, deren Fluss je
Gut und Kante höchstens d_k ist; der Optimalwert jedes Szenarioproblems (auch mit −λ^T z) ändert sich nicht.
Sie macht die dualen Zertifikate endlich (wie π ∈ [0,1] bei SNIP).
Zulässigkeits-LP (Phase 1): Fluss mit künstlichen p, n >= 0 (± b), Ziel Σ(p+n), c = 0.
Cuts:  Optimalität θ_s >= L + λ^T y;  Zulässigkeit 0 >= L + λ^T y (gültig, da Q^F_s(y) = 0 für zulässiges y).
Fixkosten nur im Master, Rekurs nur im Szenario, wie im BDD-Paper (θ_s = Rekurskosten).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .daten import Instanz

FEAS_TOL = 1e-9
OPT_TOL = 1e-9
INT_TOL = 1e-9

STATUS = {getattr(GRB, k): k.lower() for k in ("OPTIMAL", "INFEASIBLE", "UNBOUNDED", "INF_OR_UNBD", "TIME_LIMIT",
                                                 "INTERRUPTED", "NUMERIC", "SUBOPTIMAL")}


def status_name(code: int) -> str:
    return STATUS.get(code, f"status_{code}")


def umgebung() -> gp.Env:
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.start()
    return env


def parameter(md: gp.Model, threads: int = 1, seed: int = 0) -> None:
    md.Params.Threads = threads
    md.Params.Seed = seed
    md.Params.FeasibilityTol = FEAS_TOL
    md.Params.OptimalityTol = OPT_TOL
    md.Params.IntFeasTol = INT_TOL


def eps_cut(a: float, b: float) -> float:
    return 1e-6 + 1e-6 * max(abs(a), abs(b))


def eps_val(a: float, b: float) -> float:
    return 1e-6 + 1e-7 * max(abs(a), abs(b))


@dataclass(frozen=True)
class Cut:
    s: int
    art: str                    # LP, SB, LAGRANGE, FEAS
    L: float
    lam: np.ndarray
    anker: np.ndarray
    info: dict = field(default_factory=dict)

    @property
    def zulaessigkeit(self) -> bool:
        return self.art == "FEAS"

    def wert(self, y) -> float:
        return float(self.L + self.lam @ np.asarray(y, float))

    def wert_am_anker(self) -> float:
        return self.wert(self.anker)


def bester(kandidaten: list) -> Cut | None:
    best = None
    for c in kandidaten:
        if c is not None and (best is None or c.wert_am_anker() > best.wert_am_anker()):
            best = c
    return best


# ---------------------------------------------------------------------------
class Szenariomodell:
    """art: 'lp' (Kopie-LP), 'feas' (Zulässigkeits-LP mit Kopie), 'orakel' (z binär, ohne Kopie)."""

    def __init__(self, inst: Instanz, env: gp.Env, art: str, seed: int = 0):
        self.inst, self.art = inst, art
        A, K, N = inst.A, inst.K, inst.n_knoten
        md = self.md = gp.Model(art, env=env)
        parameter(md, seed=seed)
        cx = 0.0 if art == "feas" else 1.0
        self.x = [[md.addVar(lb=0.0, ub=GRB.INFINITY, obj=cx * float(inst.flusskosten[a])) for k in range(K)]
                  for a in range(A)]
        vt = GRB.BINARY if art == "orakel" else GRB.CONTINUOUS
        self.z = [md.addVar(lb=0.0, ub=1.0, vtype=vt) for a in range(A)]
        self.aus = [[a for a in range(A) if inst.fuss[a] == i] for i in range(N)]
        self.ein = [[a for a in range(A) if inst.kopf[a] == i] for i in range(N)]
        self.fluss = {}
        self.kunst = []
        for k in range(K):
            for i in range(N):
                e = gp.quicksum(self.x[a][k] for a in self.aus[i]) - gp.quicksum(self.x[a][k] for a in self.ein[i])
                if art == "feas":
                    p, n = md.addVar(obj=1.0), md.addVar(obj=1.0)
                    self.kunst += [p, n]
                    e += p - n
                self.fluss[i, k] = md.addLConstr(e, GRB.EQUAL, 0.0)
        self.kap = [md.addLConstr(float(inst.kapazitaet[a]) * self.z[a] - gp.quicksum(self.x[a]), GRB.GREATER_EQUAL,
                                  0.0) for a in range(A)]
        self.kopien = [md.addLConstr(self.z[a], GRB.EQUAL, 0.0) for a in range(A)] if art != "orakel" else []
        md.ModelSense = GRB.MINIMIZE
        self.s: int | None = None
        self.anker: np.ndarray | None = None
        self.fix: tuple = ()
        md.update()

    def rhs(self, s: int) -> np.ndarray:
        inst = self.inst
        b = np.zeros((inst.n_knoten, inst.K))
        b[inst.ursprung, np.arange(inst.K)] = inst.d[s]
        b[inst.ziel, np.arange(inst.K)] = -inst.d[s]
        return b

    def setze_szenario(self, s: int) -> None:
        if self.s == s:
            return
        inst, md = self.inst, self.md
        b = self.rhs(s)
        keys = list(self.fluss)
        md.setAttr("RHS", [self.fluss[q] for q in keys], [float(b[i, k]) for i, k in keys])
        md.setAttr("UB", [self.x[a][k] for a in range(inst.A) for k in range(inst.K)],
                   [float(inst.d[s, k]) for a in range(inst.A) for k in range(inst.K)])
        self.s = s

    def setze_anker(self, y: np.ndarray) -> None:
        if self.anker is None or not np.array_equal(self.anker, y):
            self.md.setAttr("RHS", self.kopien, [float(v) for v in y])
            self.anker = np.array(y, float)

    def setze_lambda(self, lam: np.ndarray, fix: tuple = ()) -> None:
        self.md.setAttr("Obj", self.z, [-float(v) for v in lam])
        if fix != self.fix:
            self.md.setAttr("LB", self.z, [1.0 if a in fix else 0.0 for a in range(self.inst.A)])
            self.fix = fix

    def zertifikat(self, lam: np.ndarray) -> float:
        """Gültige untere Schranke für min{c x - λ^T z} (bzw. Σ(p+n) - λ^T z) über die LP-Menge ohne Kopie,
        aus den Dualen von Fluss- und Kapazitätszeilen (μ auf >= 0, bei 'feas' w auf [-1, 1] projiziert)."""
        inst, md, s = self.inst, self.md, self.s
        keys = list(self.fluss)
        w = np.zeros((inst.n_knoten, inst.K))
        w[tuple(np.array(keys).T)] = md.getAttr("Pi", [self.fluss[q] for q in keys])
        c = inst.flusskosten
        if self.art == "feas":
            w = np.clip(w, -1.0, 1.0)
            c = np.zeros_like(c)
        mu = np.maximum(np.asarray(md.getAttr("Pi", self.kap), float), 0.0)
        b = self.rhs(s)
        d_x = c[:, None] - (w[inst.fuss] - w[inst.kopf]) + mu[:, None]          # (A, K)
        d_z = -np.asarray(lam, float) - inst.kapazitaet * mu
        return float((w * b).sum() + (np.minimum(d_x, 0.0) * inst.d[s][None, :]).sum() + np.minimum(d_z, 0.0).sum())

    def flusskosten_am_punkt(self) -> float:
        inst = self.inst
        X = np.asarray(self.md.getAttr("X", [v for row in self.x for v in row]), float).reshape(inst.A, inst.K)
        return float(inst.flusskosten @ X.sum(axis=1))

    def z_werte(self) -> np.ndarray:
        return np.asarray(self.md.getAttr("X", self.z), float)


# ---------------------------------------------------------------------------
@dataclass
class LPErgebnis:
    s: int
    status: str
    zulaessig: bool = True
    wert: float | None = None
    lam: np.ndarray | None = None
    L: float | None = None
    abweichung: float = 0.0

    def cut(self, anker) -> Cut | None:
        if self.L is None:
            return None
        return Cut(self.s, "LP" if self.zulaessig else "FEAS", self.L, self.lam.copy(), np.array(anker, float),
                   {"wert": self.wert})


def loese_lp(lp: Szenariomodell, feas: Szenariomodell, s: int, y: np.ndarray, zeit: float) -> LPErgebnis:
    """Kopie-LP; bei Unzulässigkeit Zulässigkeits-LP und klassischer Zulässigkeits-Cut (Paper Gl. (7))."""
    for m in (lp,):
        m.setze_szenario(s)
        m.setze_anker(y)
        m.md.Params.TimeLimit = max(zeit, 0.0)
        m.md.optimize()
    if lp.md.Status == GRB.OPTIMAL:
        res = LPErgebnis(s, "optimal", True, float(lp.md.ObjVal))
        res.lam = np.asarray(lp.md.getAttr("Pi", lp.kopien), float)
        res.L = lp.zertifikat(res.lam)
        res.abweichung = abs(res.L + res.lam @ y - res.wert)
        return res
    if lp.md.Status not in (GRB.INFEASIBLE, GRB.INF_OR_UNBD):
        return LPErgebnis(s, status_name(lp.md.Status))
    feas.setze_szenario(s)
    feas.setze_anker(y)
    feas.md.Params.TimeLimit = max(zeit, 0.0)
    feas.md.optimize()
    if feas.md.Status != GRB.OPTIMAL:
        return LPErgebnis(s, "feas_" + status_name(feas.md.Status), False)
    res = LPErgebnis(s, "unzulaessig", False, float(feas.md.ObjVal))
    res.lam = np.asarray(feas.md.getAttr("Pi", feas.kopien), float)
    res.L = feas.zertifikat(res.lam)
    res.abweichung = abs(res.L + res.lam @ y - res.wert)
    if res.L + res.lam @ y <= 0:          # Zertifikat trennt nicht (numerisch) -> kein Cut
        res.L = None
    return res


@dataclass
class OrakelErgebnis:
    s: int
    lam: np.ndarray
    status: str
    zeit: float
    L: float | None = None
    U: float | None = None
    z: np.ndarray | None = None
    cx: float | None = None
    punkt_ok: bool = False

    def cut(self, art: str, anker) -> Cut | None:
        if self.L is None:
            return None
        return Cut(self.s, art, self.L, self.lam.copy(), np.array(anker, float), {"U": self.U})

    def wert_am(self, anker) -> float | None:
        return None if self.L is None else float(self.L + self.lam @ anker)


def loese_orakel(m: Szenariomodell, s: int, lam: np.ndarray, zeit: float, mip_gap: float,
                 fix: tuple = ()) -> OrakelErgebnis:
    """min c x - λ^T z über X_s mit z binär; mit E1-Fixierung z_a = 1 für a ∈ fix (Prop. 3)."""
    md = m.md
    m.setze_szenario(s)
    m.setze_lambda(lam, fix)
    md.Params.MIPGap = mip_gap
    md.Params.MIPGapAbs = 0.0
    md.Params.TimeLimit = max(zeit, 0.0)
    md.optimize()
    res = OrakelErgebnis(s, np.array(lam, float), status_name(md.Status), md.Runtime)
    if md.Status in (GRB.INFEASIBLE, GRB.INF_OR_UNBD, GRB.UNBOUNDED):
        raise RuntimeError(f"Orakel Szenario {s}: {res.status}")
    bd = float(md.ObjBoundC) if md.SolCount or md.Status == GRB.OPTIMAL else math.nan
    if math.isfinite(bd) and abs(bd) < 1e20:
        res.L = bd
    if md.SolCount > 0:
        z = m.z_werte()
        zb = np.round(z)
        if np.max(np.abs(z - zb), initial=0.0) <= 1e-6:
            res.z, res.cx, res.punkt_ok = zb, m.flusskosten_am_punkt(), True
            res.U = res.cx - float(res.lam @ zb)
    if res.L is not None and res.U is not None and res.L > res.U + eps_val(res.L, res.U):
        raise RuntimeError(f"Orakel Szenario {s}: L > U ({res.L}, {res.U})")
    return res


# ---------------------------------------------------------------------------
class Master:
    """min f^T y + Σ_s p_s θ_s, θ >= 0, y ∈ [0,1] (bzw. binär), Optimalitäts- und Zulässigkeits-Cuts."""

    def __init__(self, inst: Instanz, env: gp.Env, binaer: bool = False, seed: int = 0):
        self.inst = inst
        md = self.md = gp.Model("master", env=env)
        parameter(md, seed=seed)
        vt = GRB.BINARY if binaer else GRB.CONTINUOUS
        self.y = [md.addVar(lb=0.0, ub=1.0, obj=float(inst.fixkosten[a]), vtype=vt) for a in range(inst.A)]
        self.theta = [md.addVar(lb=0.0, obj=float(inst.p[s])) for s in range(inst.S)]
        md.ModelSense = GRB.MINIMIZE
        self.cuts: list[Cut] = []
        self.zeilen: list = []

    def ausdruck(self, cut: Cut, y=None, theta=None):
        y = self.y if y is None else y
        lhs = gp.LinExpr((-cut.lam).tolist(), y)
        if not cut.zulaessigkeit:
            lhs.add((self.theta if theta is None else theta)[cut.s])
        return lhs

    def fuege_ein(self, cut: Cut) -> None:
        self.zeilen.append(self.md.addLConstr(self.ausdruck(cut), GRB.GREATER_EQUAL, float(cut.L)))
        self.cuts.append(cut)

    def loese(self, zeit: float) -> dict:
        md = self.md
        md.Params.TimeLimit = max(zeit, 0.0)
        md.optimize()
        out = {"status": status_name(md.Status), "zeit": md.Runtime}
        if md.Status != GRB.OPTIMAL:
            return out
        out["y"] = np.clip(np.asarray(md.getAttr("X", self.y), float), 0.0, 1.0)
        out["theta"] = np.asarray(md.getAttr("X", self.theta), float)
        out["obj"] = float(md.ObjVal)
        out["lb"] = self.zertifikat()
        return out

    def zertifikat(self) -> float:
        """LB = Σ w_r L_r + Σ_a min(0, f_a + Σ_r w_r λ_r,a), w >= 0, je Szenario Σ_{opt-Cuts} w <= p_s."""
        inst = self.inst
        if not self.zeilen:
            return float(np.minimum(inst.fixkosten, 0.0).sum())
        w = np.maximum(np.asarray(self.md.getAttr("Pi", self.zeilen), float), 0.0)
        opt = np.array([not c.zulaessigkeit for c in self.cuts])
        sc = np.array([c.s for c in self.cuts], int)
        summe = np.bincount(sc[opt], weights=w[opt], minlength=inst.S)
        faktor = np.where(summe > inst.p, inst.p / np.maximum(summe, 1e-300), 1.0)
        w = np.where(opt, w * faktor[sc], w)
        gy = inst.fixkosten + np.vstack([c.lam for c in self.cuts]).T @ w
        return float(np.array([c.L for c in self.cuts]) @ w + np.minimum(gy, 0.0).sum())
