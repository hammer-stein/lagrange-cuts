"""Punkte in N_ε = {λ : h(λ) ≥ (1 − ε)·h*} eines Zustands: Projektion und Mastergewinn (RIDGE_PLAN.md, Schritt 1).

h(λ) = Q_s(λ) + λᵀx̂ − θ̂_s mit Q_s(λ) = min über K^s (yobj − λᵀx) (Code-Vorzeichen, MILP `lagrange(−λ, 1)`).
Q_s ist konkav, N_ε konvex. Beide Verfahren arbeiten mit Schnittebenen aus den MILP-Lösungen des Szenarios (Start:
inneres Modell des Zustands) und bestätigen jeden Punkt per MILP mit dessen unterer Schranke (ObjBound): ein
bestätigter Punkt liegt sicher in N_ε (Toleranz 0,001·h* wie in `entartung.py`).

- `projektion(c0, w)`: min Σ w_j² (λ_j − c0_j)² über N_ε (Projektionslabel); Rückfall Strecke c0 → λ*.
- `aufstieg(punkte)`: max_λ∈N_ε min_k [Q_s(λ) + λᵀx^k − φ_s(x^k)] mit proximalem Strafterm zu λ*, also der Cut,
  der am Anker fast optimal ist und an den Punkten x^k, zu denen der Master ausweicht, möglichst hoch über der
  bisherigen Hülle φ_s liegt, ohne unnötig weit von λ* wegzugehen (für λ_c).

Der Anker x̂ ist das Optimum des erzeugenden Master-LP (geprüft 09.12.: x_M = x̂, θ_M,s = θ̂_s). Der Mastergewinn
„erster Ordnung“ (Master bleibt stehen) wäre darum genau h(λ); λ_c unterscheidet sich von λ* nur über die
Ausweichbewegung des Masters. `MasterInkr` baut den Master aus dem Cut-Protokoll schrittweise auf und misst den
echten Gewinn LB(Master + Cut) − LB(Master).
"""
from __future__ import annotations

import gurobipy as gp
import numpy as np
from gurobipy import GRB

MILP_LIMIT = 60.0


class ZustandN:
    def __init__(self, sz, b, i: int, h_stern: float, eps: float = 0.01):
        self.sz = sz
        self.m = sz.inst.m
        self.x = np.asarray(b["x"][i], float)
        self.th = float(b["theta"][i])
        self.hs = float(h_stern)
        self.tau = (1.0 - eps) * self.hs
        s = int(b["s"][i])
        hist = b["hist_daten"][b["hist_s"] == s][: int(b["n_hist"][i])]
        self.pool = [(np.asarray(h[: self.m], float), float(h[self.m])) for h in hist]
        self.milps = 0

    def q_von(self, lam) -> float:
        """Q_s(λ) per MILP (untere Schranke), Lösungen in den Vorrat."""
        e = self.sz.lagrange(-np.asarray(lam, float), 1.0, MILP_LIMIT)
        self.milps += 1
        for xp, yp in e.pool:
            self.pool.append((np.asarray(xp, float), float(yp)))
        self.pool.append((np.asarray(e.x, float), float(e.yobj)))
        return float(e.schranke)

    def h_aus_q(self, lam, q: float) -> float:
        return q + float(np.dot(lam, self.x)) - self.th

    def in_n(self, lam, q: float) -> bool:
        return self.h_aus_q(lam, q) >= self.tau - 1e-3 * self.hs

    def _modell(self, env):
        md = gp.Model(env=env)
        md.Params.OutputFlag = 0
        lam = md.addVars(self.m, lb=-GRB.INFINITY)
        return md, lam

    def _schnitte(self, md, lam, ab: int) -> int:
        """Σ_j (x̂_j − xp_j) λ_j ≥ τ + θ̂ − yp für jeden Vorratspunkt (h(λ) ≥ τ, ohne Hilfsvariable)."""
        for xp, yp in self.pool[ab:]:
            md.addLConstr(gp.LinExpr([float(self.x[j] - xp[j]) for j in range(self.m)], [lam[j] for j in range(self.m)]),
                          GRB.GREATER_EQUAL, self.tau + self.th - yp)
        return len(self.pool)

    # ------------------------------------------------------------------ Projektion
    def projektion(self, env, c0, lam_stern, w, max_milps: int = 30, bisekt: int = 8):
        """Gibt (λ, Art, Q) zurück: Art 0 = c0 liegt schon in N_ε, 1 = Projektion bestätigt, 2 = Strecke zu λ*,
        −1 = nichts bestätigt (dann λ*)."""
        c0 = np.asarray(c0, float)
        q0 = self.q_von(c0)
        if self.in_n(c0, q0):
            return c0, 0, q0
        md, lam = self._modell(env)
        md.setObjective(gp.quicksum(float(w[j] ** 2) * (lam[j] - float(c0[j])) * (lam[j] - float(c0[j]))
                                    for j in range(self.m)), GRB.MINIMIZE)
        gesehen = 0
        for _ in range(max_milps):
            gesehen = self._schnitte(md, lam, gesehen)
            md.optimize()
            if md.Status != GRB.OPTIMAL:
                break
            c = np.array([lam[j].X for j in range(self.m)])
            q = self.q_von(c)
            if self.in_n(c, q):
                md.dispose()
                return c, 1, q
        md.dispose()
        lam_stern = np.asarray(lam_stern, float)
        lo, hi, q_hi = 0.0, 1.0, None
        for _ in range(bisekt):
            t = 0.5 * (lo + hi)
            c = c0 + t * (lam_stern - c0)
            q = self.q_von(c)
            if self.in_n(c, q):
                hi, q_hi = t, q
            else:
                lo = t
        if q_hi is not None:
            return c0 + hi * (lam_stern - c0), 2, q_hi
        return lam_stern, -1, float("nan")

    # ------------------------------------------------------------------ Aufstieg für λ_c
    def aufstieg(self, env, punkte, lam_stern, q_stern: float, gamma: float, max_milps: int = 15, box: float = 10.0):
        """Proximaler Aufstieg (strikt konkav, also eindeutig):
            max_λ∈N_ε  min_k [Q(λ) + λᵀx^k − φ^k] / h*  −  (γ/2) · RMS_j(w_j (λ_j − λ*_j))²,
        w_j = sk / (1 + |λ*_j sk|) (Ableitung von slog wie in der Projektion). Ohne den Strafterm ist das Maximum
        nicht eindeutig (flache Strahlen: Koordinaten mit x^k_j ∈ {0, 1}) und ein reines LP-Schnittebenenverfahren
        findet kaum bestätigte Punkte (Probe 09.12.). Box |λ_j − λ*_j| ≤ box·R nur als Sicherung.
        Zulässigkeit ohne Zusatz-MILP: Liegt ein Iterat c außerhalb von N_ε, gilt wegen Konkavität von h auf der
        Strecke λ* → c die Schranke h ≥ (1 − t)·h(λ*) + t·h(c); mit t = (h(λ*) − τ) / (h(λ*) − h(c)) liegt der Punkt
        sicher in N_ε, und sein Ziel ist mindestens die Mischung der Ziele (min konkaver Funktionen ist konkav).
        Der beste Kandidat bekommt am Ende ein MILP für seinen Cut. Gibt (λ, Q, Wert, Strafe, Restlücke, Box berührt)
        zurück oder None (λ* selbst nicht in N_ε)."""
        ls = np.asarray(lam_stern, float)
        sk = self.m / max(abs(self.th), 1.0)
        w = sk / (1.0 + np.abs(ls * sk))
        R = box * max(float(np.mean(np.abs(ls))), max(abs(self.th), 1.0) / self.m)
        md, lam = self._modell(env)
        for j in range(self.m):
            lam[j].LB, lam[j].UB = float(ls[j] - R), float(ls[j] + R)
        t = md.addVar(lb=-GRB.INFINITY)                 # t ≤ Q(λ) über den Vorrat
        v = md.addVar(lb=-GRB.INFINITY)
        for xk, phik in punkte:
            md.addLConstr(v <= t + gp.LinExpr([float(a) for a in xk], [lam[j] for j in range(self.m)]) - float(phik))
        md.addLConstr(t + gp.LinExpr([float(a) for a in self.x], [lam[j] for j in range(self.m)]) - self.th
                      >= self.tau)
        strafe_koef = 0.5 * gamma / self.m
        md.setObjective(v / self.hs - strafe_koef * gp.quicksum(float(w[j] ** 2) * (lam[j] - float(ls[j]))
                                                                 * (lam[j] - float(ls[j])) for j in range(self.m)),
                        GRB.MAXIMIZE)
        gesehen = 0

        def q_schnitte(ab):
            for xp, yp in self.pool[ab:]:
                md.addLConstr(t + gp.LinExpr([float(a) for a in xp], [lam[j] for j in range(self.m)]) <= yp)
            return len(self.pool)

        def wert_von(c, q):
            return min(q + float(np.dot(c, xk)) - float(phik) for xk, phik in punkte)

        def strafe_von(c):
            return strafe_koef * float(np.sum((w * (c - ls)) ** 2))

        if not self.in_n(ls, q_stern):
            md.dispose()
            return None
        h_s, w_s = self.h_aus_q(ls, q_stern), wert_von(ls, q_stern)
        bester, schranke = [ls, w_s, 0.0, False, w_s / self.hs], np.inf     # Kandidat λ* (Strafe 0)
        for _ in range(max_milps):
            gesehen = q_schnitte(gesehen)
            md.optimize()
            if md.Status != GRB.OPTIMAL:
                break
            c = np.array([lam[j].X for j in range(self.m)])
            schranke = md.ObjVal                            # obere Schranke des Optimums (äußeres Modell)
            q = self.q_von(c)
            hc, wc = self.h_aus_q(c, q), wert_von(c, q)
            if hc >= self.tau:
                k, wk = c, wc
            else:                                           # sicherer Punkt auf der Strecke λ* → c
                tt = (h_s - self.tau) / (h_s - hc)
                k, wk = ls + tt * (c - ls), (1 - tt) * w_s + tt * wc
            ziel = wk / self.hs - strafe_von(k)
            if ziel > bester[-1]:
                rand = bool(np.any(np.abs(np.abs(k - ls) - R) <= 1e-6 * max(R, 1.0)))
                bester = [k, wk, strafe_von(k), rand, ziel]
            if schranke - bester[-1] <= 1e-3:
                break
        md.dispose()
        k, wk, strafe, rand, ziel = bester
        q = q_stern if k is ls else self.q_von(k)            # Cut des Kandidaten (Schranke wie überall)
        return k, q, wert_von(k, q), strafe, schranke - ziel, rand


class MasterInkr:
    """Erzeugender Master, schrittweise aus dem Cut-Protokoll (Zustände in zeitlicher Reihenfolge)."""

    def __init__(self, inst, b, env):
        from sslp_wirte.modell import Master
        self.ma = Master(inst, env)
        self.b = b
        self.n = 0
        self.cs = np.asarray(b["cut_s"], int)

    def bis(self, n: int) -> float:
        if n < self.n:
            raise ValueError("Zustände nicht in zeitlicher Reihenfolge")
        b = self.b
        for j in range(self.n, n):
            self.ma.cut_einfuegen(int(b["cut_s"][j]), float(b["cut_a"][j]), b["cut_b"][j], float(b["cut_rhs"][j]))
        self.n = n
        self.ma.md.update()
        self.lb0, self.x0, _ = self.ma.loesen()
        return self.lb0

    def huelle(self, s: int, x: np.ndarray) -> float:
        """φ_s(x) = größte Untergrenze für θ_s aus den bisherigen Zeilen von Szenario s."""
        b, k = self.b, np.flatnonzero(self.cs[: self.n] == s)
        if len(k) == 0:
            return -np.inf
        return float(np.max((b["cut_rhs"][k] - b["cut_b"][k] @ x) / b["cut_a"][k]))

    def gewinn(self, s: int, lam, q: float) -> tuple[float, np.ndarray]:
        """LB(Master + Cut θ_s ≥ Q + λᵀx) − LB(Master) und der neue Masterpunkt x."""
        ma = self.ma
        zeile = ma.md.addLConstr(ma.theta[s] - gp.LinExpr([float(a) for a in lam], ma.x), GRB.GREATER_EQUAL, float(q))
        lb, x, _ = ma.loesen()
        ma.md.remove(zeile)
        ma.md.update()
        return float(lb - self.lb0), x
