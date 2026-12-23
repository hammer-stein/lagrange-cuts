"""Gurobi-Modelle für SSLP, gemeinsam für beide Wirte (C&L-Notation, siehe daten.py).

Je Szenario drei dauerhafte Modelle, Variablen- und Zeilenreihenfolge wie bei C&L (`sslpMaster.Initialize`),
damit Simplex- und MIP-Pfade möglichst gleich laufen:
- Lagrange-Unterproblem (MILP, `scensub`): Q*_s(π, π0) = min π^T x + π0 (q0^T y0 − q^T y) über
  K^s = {(x, y, y0): x, y binär, Kapazität, Zuordnung}. Bleibt zwischen Aufrufen bestehen (Warmstart wie C&L).
- Rekurs-MILP (`scenrc`): exaktes Q_s(x) bei festem binärem x (UB, Integer-L-Shaped-Cuts).
- Rekurs-LP: LP-Relaxierung von scenrc, vor jeder Lösung zurückgesetzt (C&L baut sie mit `relax()` jedes Mal
  neu, also Kaltstart). Liefert den Benders-Cut θ_s >= const + g^T x mit g_j = u · Dual der Kapazitätszeile j.
Master-LP: Variablen θ (S, frei) vor x ∈ [0,1]^m, Ziel p^T θ + c^T x, Cuts als Zeilen.

Klassische gurobipy-Schnittstelle (Variablenlisten, LinExpr): die Matrix-Schnittstelle bräuchte scipy, das in
der gemeinsamen Umgebung `PROX/.venv-bdd3` fehlt.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .daten import Instanz


def umgebung(threads: int = 1) -> gp.Env:
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.setParam("Threads", threads)
    env.start()
    return env


def _lin(koef, variablen) -> gp.LinExpr:
    return gp.LinExpr([float(k) for k in koef], list(variablen))


@dataclass
class Unterergebnis:
    """Ergebnis eines Lagrange-Unterproblems (wie `SolveScenSub` bei C&L)."""
    wert: float                    # Zielwert der besten Lösung
    schranke: float                # duale Schranke (ObjBound): gültiger Achsenabschnitt
    x: np.ndarray                  # x der besten Lösung
    yobj: float                    # q0^T y0 − q^T y der besten Lösung
    pool: list[tuple[np.ndarray, float]] = field(default_factory=list)   # weitere Lösungen (x, yobj)
    status: int = GRB.OPTIMAL
    zeit: float = 0.0


def _rekursteil(md: gp.Model, inst: Instanz, h: np.ndarray, vtype: str, x: list | None):
    """y (n×m, zeilenweise wie C&L), y0, Kapazitätszeilen und Zuordnungszeilen; gibt (y, y0, kap) zurück."""
    m, n = inst.m, inst.n
    y = [[md.addVar(lb=0.0, ub=1.0, vtype=vtype, obj=-float(inst.q[i, j])) for j in range(m)] for i in range(n)]
    y0 = [md.addVar(lb=0.0, obj=float(inst.q0[j])) for j in range(m)]
    kap = []
    for j in range(m):
        e = _lin(inst.d[:, j], [y[i][j] for i in range(n)]) - y0[j]
        if x is not None:
            e -= inst.u * x[j]
        kap.append(md.addLConstr(e, GRB.LESS_EQUAL, 0.0))
    for i in range(n):
        md.addLConstr(gp.quicksum(y[i]), GRB.EQUAL, float(h[i]))
    return y, y0, kap


class Szenario:
    """Die drei Modelle eines Szenarios s."""

    def __init__(self, inst: Instanz, s: int, env: gp.Env, f32: bool = False):
        self.inst, self.s = inst, s
        # f32: Rechnung wie der C&L-Code unter NumPy >= 2 (nur zur Prüfung gegen das Original auf diesem Rechner):
        # Zielkoeffizienten −π0·q und π0·q0 sowie yobj in float32. Sonst float64 wie C&L unter NumPy 1 ([K3]).
        self.f32 = f32
        self._q32 = list(inst.q.astype(np.float32).reshape(-1))
        self._q032 = list(inst.q0.astype(np.float32))
        self._qf = inst.q.reshape(-1).tolist()
        self._q0f = inst.q0.tolist()
        h = inst.h[:, s]
        # Lagrange-Unterproblem: x, dann y, dann y0 (Reihenfolge wie C&L)
        md = gp.Model(env=env)
        md.ModelSense = GRB.MINIMIZE
        self.lx = [md.addVar(vtype=GRB.BINARY, obj=float(inst.c[j])) for j in range(inst.m)]
        self.ly, self.ly0, _ = _rekursteil(md, inst, h, GRB.BINARY, self.lx)
        self.ly_flach = [v for zeile in self.ly for v in zeile]
        md.update()
        self.lagr = md
        # Rekurs-MILP und Rekurs-LP (rechte Seite der Kapazität = u·x)
        self.rc = gp.Model(env=env)
        self.rc.ModelSense = GRB.MINIMIZE
        _, _, self.rc_kap = _rekursteil(self.rc, inst, h, GRB.BINARY, None)
        self.rc.update()
        self.lp = gp.Model(env=env)
        self.lp.ModelSense = GRB.MINIMIZE
        _, _, self.lp_kap = _rekursteil(self.lp, inst, h, GRB.CONTINUOUS, None)
        self.lp.update()
        # Speicher der vollen Lösungen (nur Lbb + λ̄ mit MIP-Start, S2): Schlüssel (x, yobj) wie im inneren Modell,
        # Wert = dünn besetzter Vektor aller Variablen (Indizes, Werte). None = aus (Standard, kein Mehraufwand).
        self.speicher: dict | None = None

    # -- Lagrange-Unterproblem ------------------------------------------------------------
    def lagrange(self, pi: np.ndarray, pi0: float, zeitlimit: float) -> Unterergebnis:
        inst, md = self.inst, self.lagr
        m, n = inst.m, inst.n
        md.Params.TimeLimit = max(zeitlimit, 0.0)
        md.setAttr("Obj", self.lx, [float(v) for v in pi])
        if self.f32:
            p32 = np.float32(pi0)
            md.setAttr("Obj", self.ly_flach, [float(-p32 * v) for v in self._q32])
            md.setAttr("Obj", self.ly0, [float(p32 * v) for v in self._q032])
        else:
            md.setAttr("Obj", self.ly_flach, [-pi0 * v for v in self._qf])
            md.setAttr("Obj", self.ly0, [pi0 * v for v in self._q0f])
        md.optimize()
        if md.SolCount == 0:
            raise RuntimeError(f"Lagrange-Unterproblem s={self.s}: keine Lösung (Status {md.Status})")
        x = np.asarray(md.getAttr("X", self.lx), dtype=float)
        erg = Unterergebnis(wert=md.ObjVal, schranke=md.ObjBound, x=x,
                            yobj=self._yobj(md.getAttr("X", self.ly_flach), md.getAttr("X", self.ly0)),
                            status=md.Status, zeit=md.Runtime)
        alle = md.getVars()
        for k in range(1, md.SolCount):
            md.Params.SolutionNumber = k
            xn = md.getAttr("Xn", alle)
            erg.pool.append((np.asarray(xn[:m], dtype=float), self._yobj(xn[m:m + n * m], xn[m + n * m:])))
            if self.speicher is not None:
                self._merken(erg.pool[-1][0], erg.pool[-1][1], xn)
        if pi0 < 1e-4:                 # wie C&L: yobj bei kaum gewichtetem Rekurs exakt nachrechnen
            erg.yobj = self.rekurs_exakt(x)
            erg.wert = sum(float(pi[j]) * float(x[j]) for j in range(m)) + pi0 * erg.yobj
        if self.speicher is not None:          # beste Lösung mit dem yobj, das ins innere Modell geht
            self._merken(erg.x, erg.yobj, md.getAttr("X", alle))
        return erg

    @staticmethod
    def schluessel(x, yobj) -> tuple[bytes, float]:
        """Schlüssel eines Punkts des inneren Modells: x gerundet (binär), yobj unverändert."""
        return np.rint(np.asarray(x, dtype=float)).astype(np.int8).tobytes(), float(yobj)

    def _merken(self, x, yobj, werte: list) -> None:
        w = np.asarray(werte, dtype=float)
        idx = np.flatnonzero(np.abs(w) > 1e-9).astype(np.int32)
        self.speicher.setdefault(self.schluessel(x, yobj), (idx, w[idx]))

    def zweitmodell(self) -> "Szenario":
        """Eigenes Lagrange-Modell für fremde Ziele (λ̄-MILPs, S1/S2): flache Kopie dieses Szenarios mit kopiertem
        Lagrange-Modell, also eigenem Warmstart; Rekurs-Modelle und `speicher` werden geteilt."""
        k = copy.copy(self)
        k.lagr = self.lagr.copy()
        v = k.lagr.getVars()
        m, n = self.inst.m, self.inst.n
        k.lx, k.ly_flach, k.ly0 = v[:m], v[m:m + n * m], v[m + n * m:]
        k.ly = [k.ly_flach[i * m:(i + 1) * m] for i in range(n)]
        return k

    def start_setzen(self, voll: tuple[np.ndarray, np.ndarray] | None) -> None:
        """MIP-Start für das nächste `lagrange` (voller dünner Vektor aus `speicher`); None löscht ihn."""
        alle = self.lagr.getVars()
        if voll is None:
            self.lagr.setAttr("Start", alle, [GRB.UNDEFINED] * len(alle))
            return
        w = np.zeros(len(alle))
        w[voll[0]] = voll[1]
        self.lagr.setAttr("Start", alle, w.tolist())

    def _yobj(self, y: list, y0: list):
        """q0^T y0 − q^T y, Summe der Reihe nach (i, dann j) wie C&L; im f32-Modus als float32."""
        if self.f32:
            a = np.float32(0)
            for qv, yv in zip(self._q32, y):
                a = a + qv * yv
            b = np.float32(0)
            for qv, yv in zip(self._q032, y0):
                b = b + qv * yv
            return -a + b
        a = 0.0
        for qv, yv in zip(self._qf, y):
            a += qv * yv
        b = 0.0
        for qv, yv in zip(self._q0f, y0):
            b += qv * yv
        return -a + b

    # -- Rekurs -----------------------------------------------------------------------------
    def _rhs(self, kap: list, x: np.ndarray) -> None:
        for j, zeile in enumerate(kap):
            zeile.RHS = self.inst.u * float(x[j])

    def rekurs_exakt(self, x: np.ndarray, zeitlimit: float = float("inf")) -> float:
        """Q_s(x) für binäres x per MILP (wie `SolveRecourse`)."""
        self._rhs(self.rc_kap, x)
        self.rc.Params.TimeLimit = zeitlimit
        self.rc.optimize()
        if self.rc.Status != GRB.OPTIMAL:
            raise RuntimeError(f"Rekurs-MILP s={self.s}: Status {self.rc.Status}")
        return self.rc.ObjVal

    def benders(self, x: np.ndarray) -> tuple[float, float, np.ndarray]:
        """LP-Rekurs bei x: (Wert, const, g) mit Q_s^LP(x') >= const + g^T x' (wie `SolveBendersSub`)."""
        self._rhs(self.lp_kap, x)
        self.lp.reset(0)
        self.lp.optimize()
        if self.lp.Status != GRB.OPTIMAL:
            raise RuntimeError(f"Rekurs-LP s={self.s}: Status {self.lp.Status}")
        g = self.inst.u * np.asarray(self.lp.getAttr("Pi", self.lp_kap), dtype=float)
        wert = self.lp.ObjVal
        # Summe der Reihe nach wie bei C&L (np.dot rundet anders; Abweichungen von 1e-13 wachsen im Level-Pfad)
        return wert, wert - sum(float(g[j]) * float(x[j]) for j in range(len(g))), g


class Master:
    """Master-LP mit θ_s (frei) und x ∈ [0,1]^m; Cuts nur hinzufügen, nie löschen."""

    def __init__(self, inst: Instanz, env: gp.Env):
        self.inst = inst
        md = gp.Model(env=env)
        md.ModelSense = GRB.MINIMIZE
        self.theta = [md.addVar(lb=-GRB.INFINITY) for _ in range(inst.S)]
        self.x = [md.addVar(lb=0.0, ub=1.0) for _ in range(inst.m)]
        md.update()
        self.md = md
        self.cuts: list[tuple[int, int, float, np.ndarray, float]] = []   # Protokoll (s, Art 0=Benders 1=Lagrange,
        self.ziel_setzen()                                                  # a, b, rhs): a·θ_s + bᵀx >= rhs

    def _zielausdruck(self) -> gp.LinExpr:
        return _lin(np.r_[self.inst.p, self.inst.c], self.theta + self.x)

    def ziel_setzen(self) -> None:
        self.md.setObjective(self._zielausdruck(), GRB.MINIMIZE)

    def werte(self) -> tuple[np.ndarray, np.ndarray]:
        return (np.asarray(self.md.getAttr("X", self.x), dtype=float),
                np.asarray(self.md.getAttr("X", self.theta), dtype=float))

    def loesen(self) -> tuple[float, np.ndarray, np.ndarray]:
        self.md.optimize()
        if self.md.Status != GRB.OPTIMAL:
            raise RuntimeError(f"Master: Status {self.md.Status}")
        x, theta = self.werte()
        return self.md.ObjVal, x, theta

    def benders_cut(self, s: int, const: float, g: np.ndarray) -> gp.Constr:
        """θ_s >= const + g^T x."""
        self.cuts.append((s, 0, 1.0, -np.asarray(g, dtype=float), float(const)))
        return self.md.addLConstr(self.theta[s] - _lin(g, self.x), GRB.GREATER_EQUAL, float(const))

    def lagrange_cut(self, s: int, pi: np.ndarray, pi0: float, L: float) -> gp.Constr:
        """π0 θ_s + π^T x >= L (C&L (17); L = Q*_s(π, π0) bzw. eine gültige Untergrenze davon)."""
        self.cuts.append((s, 1, float(pi0), np.asarray(pi, dtype=float).copy(), float(L)))
        return self.md.addLConstr(float(pi0) * self.theta[s] + _lin(pi, self.x), GRB.GREATER_EQUAL, float(L))

    def cut_einfuegen(self, s: int, a: float, b: np.ndarray, rhs: float) -> gp.Constr:
        """Zeile a·θ_s + bᵀx >= rhs aus dem Protokoll (Wiederaufbau des Masters an einem Anker)."""
        self.cuts.append((s, -1, float(a), np.asarray(b, dtype=float).copy(), float(rhs)))
        return self.md.addLConstr(float(a) * self.theta[s] + _lin(b, self.x), GRB.GREATER_EQUAL, float(rhs))

    def projektion(self, x_mitte: np.ndarray, niveau: float) -> np.ndarray:
        """Level-Schritt: argmin ||x − x_mitte||² mit p^T θ + c^T x <= niveau über die Cuts (wie C&L)."""
        md = self.md
        zeile = md.addLConstr(self._zielausdruck(), GRB.LESS_EQUAL, float(niveau))
        qe = gp.QuadExpr()
        for j, v in enumerate(self.x):
            qe.add((v - float(x_mitte[j])) * (v - float(x_mitte[j])))
        md.setObjective(qe, GRB.MINIMIZE)
        try:
            md.optimize()
            if md.Status in (GRB.NUMERIC, GRB.SUBOPTIMAL):
                md.Params.NumericFocus = 3
                md.Params.BarHomogeneous = 1
                md.optimize()
                md.Params.NumericFocus = 0
                md.Params.BarHomogeneous = -1
            if md.Status == GRB.OPTIMAL or (md.Status == GRB.SUBOPTIMAL and md.SolCount > 0):
                x_neu = np.asarray(md.getAttr("X", self.x), dtype=float)
            elif md.Status == GRB.NUMERIC and md.SolCount > 0:
                x_neu = np.asarray(md.getAttr("X", self.x), dtype=float)
            else:
                raise RuntimeError(f"Level-Projektion: Status {md.Status}")
        finally:
            md.remove(zeile)
            self.ziel_setzen()
            md.update()
        return x_neu
