"""Nachbau der Cut-Familien von Deng & Xie (arXiv 2411.01229 v2, Abschnitte 3 und 5.1) auf SMRCSP.

Arme (Abschnitt 5.1, alle mit derselben Wurzelphase: Benders-Cuts bis die LP-Relaxation optimal ist, danach
Branch-and-Cut über den Lazy-Callback von Gurobi, Cuts an ganzzahligen Lösungen):
  L   Integer-L-Shaped-Cuts
  B   Benders-Cuts + Integer-L-Shaped-Cuts
  SB  strengthened Benders (Zou et al. 2019: Benders-Steigung, Achsenabschnitt aus dem Szenario-MILP) + L-Shaped
  R   ReLU-Lagrange-Cuts: L-Shaped-Steigung, verstärkt mit dem Stren-LP (Abschnitt 3.3/3.4)

Vorzeichen (im Paper zweimal verdruckt, an den Beispielen 3.2/3.5 nachgerechnet, siehe today/plan-smrcsp-dx-rls-nlrb.md):
  π̂ = (Q_s(x̂) − L)·χ, χ_i = 2x̂_i − 1;  Cut θ_s ≥ Q_s(x̂) + πᵀ(x − x̂);  Dominanz diag(χ)η ≤ 0;
  bei Unbeschränktheit Box diag(χ)η ≥ −(Q_s(x̂) − L);  Stren-LP unzulässig → L-Shaped-Cut bleibt.

Lesarten, die das Paper offen lässt (Schalter in `Lesart`, Hauptlesart = Standardwerte):
  multi        False: ein θ, summierte Cuts (Algorithmen 1/2); True: θ_s je Szenario
  cut_var      "xz": erste Stufe = (x, z) wie im Paper; "x": Cuts nur über x (Q_s hängt nicht von z ab)
  L            "analytisch": L_s = Σ_b a_b^s (T0 + p_b); "null": L_s = 0;
               "stern": L_s = L_s* = min_{x∈X} Q_s(x) aus dem Szenario-MILP (Def. 3.19; Zeit zählt mit);
               gilt für die L-Shaped-Cuts der Arme L, B, SB
  L_R          None (= L) oder eigener Wert für R (π̂ = (Q − L)χ und Box); Deng & Xie nennen nur „a valid lower
               bound“ und bei R den Zielschnitt mit L_s*, ob alle Arme dasselbe L haben, bleibt offen
  zielschnitt  False; True: (q^s)ᵀy ≥ L_s* mit L_s* = min_{x∈X} Q_s(x) im Stren-LP (Def. 3.19)
  r_benders    False; True: Arm R fügt zusätzlich Benders-Cuts ein (Abschnitt 3.4 „can also combine“)
  feste        False; True: η = 0 auf Variablen, die über X fest sind (Job mit nur einem Startfenster, p_j = T).
               X ist dann nicht volldimensional, das Stren-LP ist sonst stets unbeschränkt und braucht die Box
               (Fußnote zu Strategie 1: η im Nullraum der affinen Hülle von X wählen)
Gurobi: MIPGap 1e-4 (Abbruch 0,01 %), sonst Standard; Threads je Auftrag (bei uns 1).
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .daten import Instanz

ARME = ("L", "B", "SB", "R")


@dataclass
class Lesart:
    multi: bool = False
    cut_var: str = "xz"
    L: str = "analytisch"
    zielschnitt: bool = False
    r_benders: bool = False
    feste: bool = False
    L_R: str | None = None


# Lesarten für R1 (today/plan-smrcsp-dx-rls-nlrb.md, Abschnitt 1.5); in R0 entschieden: Cuts über x, feste raus
LESARTEN = {
    "muster": Lesart(cut_var="x", feste=True, L_R="stern", zielschnitt=True),            # R mit L*, L/B/SB analytisch
    "muster_m": Lesart(cut_var="x", feste=True, L_R="stern", zielschnitt=True, multi=True),
    "stern": Lesart(cut_var="x", feste=True, L="stern", zielschnitt=True),               # alle Arme mit L*
    "stern_m": Lesart(cut_var="x", feste=True, L="stern", zielschnitt=True, multi=True),
}


# ---------------------------------------------------------------------------------------------------------------------
class StrenLP:
    """Stren-LP (Deng & Xie, Abschnitt 3.3) für ein Szenario, allgemein beschrieben.

    Inneres LP über v = (erste Stufe 0..n-1, Rekurs n..n+m-1), v ≥ 0:
        min qᵀy + πᵀ(x̂ − x)  u.d.N.  Zeilen (Koeffizienten, Sinn '>', '<', '=', rechte Seite), v ≤ ub,
                                     No-Good −χᵀx_C ≥ 1 − Σ_{i∈C} x̂_i  (C = Cut-Variablen).
    Das Stren-LP ist min χᵀη über das LP-Dual dieses inneren LP (Wert ≥ Q_s(x̂)), mit π = π̂ + η auf C.
    Erste-Stufe-Variablen außerhalb von C haben im inneren LP Kosten 0.
    """

    def __init__(self, n: int, q: np.ndarray, zeilen: list, ub: np.ndarray, cut: list[int], env: gp.Env | None = None,
                 nogood: bool = True, fest: list[int] = ()):
        self.n, self.m, self.cut, self.nogood, self.fest = n, len(q), list(cut), nogood, set(fest)
        mod = gp.Model(env=env) if env is not None else gp.Model()
        mod.Params.OutputFlag = 0
        mod.Params.DualReductions = 0
        spalten: list[list[tuple[int, float]]] = [[] for _ in range(n + self.m)]
        alle = list(zeilen) + [({j: 1.0}, "<", float(ub[j])) for j in range(n + self.m) if np.isfinite(ub[j])]
        self.mu = []
        wert = gp.LinExpr()
        for r, (koeff, sinn, rhs) in enumerate(alle):
            lb, ubm = {">": (0.0, GRB.INFINITY), "<": (-GRB.INFINITY, 0.0), "=": (-GRB.INFINITY, GRB.INFINITY)}[sinn]
            v = mod.addVar(lb=lb, ub=ubm)
            self.mu.append(v)
            if rhs != 0.0:
                wert.add(v, float(rhs))
            for j, a in koeff.items():
                spalten[j].append((r, float(a)))
        self.mu_ng = mod.addVar(lb=0.0, ub=GRB.INFINITY if nogood else 0.0)
        self.eta = {i: mod.addVar(lb=-GRB.INFINITY) for i in self.cut}
        self.spalte = {}
        for j in range(n + self.m):
            e = gp.LinExpr([a for _, a in spalten[j]], [self.mu[r] for r, _ in spalten[j]])
            if j in self.eta:
                e.add(self.eta[j])
                e.add(self.mu_ng, 0.0)
            c = float(q[j - n]) if j >= n else 0.0
            self.spalte[j] = mod.addConstr(e <= c)
        wert.add(self.mu_ng, 0.0)
        for i in self.cut:
            wert.add(self.eta[i], 0.0)
        self.wert = mod.addConstr(wert >= 0.0)
        mod.update()
        self.mod = mod

    def loese(self, xh: np.ndarray, Q: float, L: float) -> tuple[str, np.ndarray]:
        """xh: Werte der Cut-Variablen (Reihenfolge self.cut). Rückgabe (Status, π auf den Cut-Variablen).
        Status: 'opt' (Stren-LP optimal), 'box' (erst nach Box optimal), 'ls' (L-Shaped bleibt)."""
        mod = self.mod
        chi = 2.0 * np.asarray(xh, float) - 1.0
        pih = (Q - L) * chi
        for k, i in enumerate(self.cut):
            mod.chgCoeff(self.spalte[i], self.mu_ng, -chi[k])
            self.spalte[i].RHS = -pih[k]
            mod.chgCoeff(self.wert, self.eta[i], float(xh[k]))
            if i in self.fest:
                self.eta[i].LB, self.eta[i].UB = 0.0, 0.0
            elif chi[k] > 0:
                self.eta[i].LB, self.eta[i].UB = -GRB.INFINITY, 0.0
            else:
                self.eta[i].LB, self.eta[i].UB = 0.0, GRB.INFINITY
        mod.chgCoeff(self.wert, self.mu_ng, 1.0 - float(np.sum(xh)))
        self.wert.RHS = Q - float(xh @ pih)
        mod.setObjective(gp.quicksum(chi[k] * self.eta[i] for k, i in enumerate(self.cut)), GRB.MINIMIZE)
        mod.optimize()
        status = "opt"
        if mod.Status == GRB.UNBOUNDED:
            for k, i in enumerate(self.cut):
                if i in self.fest:
                    continue
                if chi[k] > 0:
                    self.eta[i].LB = -(Q - L)
                else:
                    self.eta[i].UB = Q - L
            mod.optimize()
            status = "box"
        if mod.Status != GRB.OPTIMAL:
            return "ls", pih
        return status, pih + np.array([self.eta[i].X for i in self.cut])


# ---------------------------------------------------------------------------------------------------------------------
class DX:
    """SMRCSP-Daten, Teilmodelle und die vier Arme."""

    def __init__(self, I: Instanz, lesart: Lesart | None = None, threads: int = 1):
        self.I, self.les = I, lesart or Lesart()
        self.env = gp.Env(empty=True)
        self.env.setParam("OutputFlag", 0)
        self.env.setParam("Threads", threads)
        self.env.start()
        self.threads = threads
        self.xidx, self.zidx = I.x_index(), I.z_index()
        self.yidx, self.uidx = I.y_index(), I.u_index()
        self.nx, self.nz = len(self.xidx), len(self.zidx)
        self.n = self.nx + self.nz
        self.ny = len(self.yidx) + len(self.uidx)
        self.xpos = {jt: i for i, jt in enumerate(self.xidx)}
        self.zpos = {tk: self.nx + i for i, tk in enumerate(self.zidx)}
        self.ypos = {bt: i for i, bt in enumerate(self.yidx)}
        self.upos = {tk: len(self.yidx) + i for i, tk in enumerate(self.uidx)}
        self.c = np.array([I.kosten_x(j, t) for (j, t) in self.xidx] + [float(I.b[k]) for (t, k) in self.zidx])
        self.q = np.array([I.kosten_y(b, t) for (b, t) in self.yidx] + [float(I.b[k]) for (t, k) in self.uidx])
        self.p = np.full(I.N, 1.0 / I.N)
        self.cut = list(range(self.n)) if self.les.cut_var == "xz" else list(range(self.nx))
        self.kap = [(t, k) for t in range(I.T0 + 1, I.T + I.T0 + 1) for k in range(I.K)]
        # Kopplung der Kapazitätszeilen der zweiten Stufe an x: (t,k) -> {i: r_jk}
        self.koppel = {}
        for (t, k) in self.kap:
            d: dict[int, float] = {}
            for j in range(I.nJ):
                for tau in I.S(j, t):
                    i = self.xpos[(j, tau)]
                    d[i] = d.get(i, 0.0) + float(I.r[j][k])
            self.koppel[t, k] = d
        self.Ls = self._schranke(self.les.L)
        self.LsR = self._schranke(self.les.L_R or self.les.L)
        self._rc, self._lp, self._sb, self._st = {}, {}, {}, {}
        self.qcache: list[dict] = [dict() for _ in range(I.N)]
        self.stat = {"stren_opt": 0, "stren_box": 0, "stren_ls": 0, "mipsol": 0, "cuts": 0,
                     "t_rekurs": 0.0, "t_lp": 0.0, "t_sb": 0.0, "t_stren": 0.0}

    # --- Zeilen ------------------------------------------------------------------------------------------------------
    def zeilen_erste(self) -> list:
        """Nebenbedingungen der ersten Stufe als (Koeffizienten über Spalten 0..n-1, Sinn, rechte Seite)."""
        I, z = self.I, []
        for j in range(I.nJ):
            z.append(({self.xpos[(j, t)]: 1.0 for t in I.fenster(j)}, "=", 1.0))
        for t in range(1, I.T0 + 1):
            for k in range(I.K):
                d: dict[int, float] = {}
                for j in range(I.nJ):
                    for tau in I.S(j, t):
                        d[self.xpos[(j, tau)]] = d.get(self.xpos[(j, tau)], 0.0) + float(I.r[j][k])
                d[self.zpos[(t, k)]] = -I.M
                z.append((d, "<", float(I.R[k])))
        return z

    def zeilen_rekurs(self, s: int, off: int, mit_x: bool) -> list:
        """Zeilen der zweiten Stufe; Rekursspalten ab `off`. mit_x: x auf der linken Seite (Spalten 0..nx-1)."""
        I, z = self.I, []
        for b in range(I.nB):
            z.append(({off + self.ypos[(b, t)]: 1.0 for t in I.fensterB(b)}, "=", float(I.a[s][b])))
        for (t, k) in self.kap:
            d = {off + self.ypos[(b, tau)]: float(I.rB[b][k]) for b in range(I.nB) for tau in I.SB(b, t)}
            d[off + self.upos[(t, k)]] = -I.M
            if mit_x:
                d.update(self.koppel[t, k])
            z.append((d, "<", float(I.R[k])))
        return z

    def _modell(self, zeilen: list, nvar: int, obj: np.ndarray, binaer: bool) -> tuple[gp.Model, list, list]:
        m = gp.Model(env=self.env)
        v = m.addVars(nvar, lb=0.0, ub=1.0, obj=list(obj), vtype=GRB.BINARY if binaer else GRB.CONTINUOUS)
        v = [v[i] for i in range(nvar)]
        cons = []
        for koeff, sinn, rhs in zeilen:
            e = gp.LinExpr(list(koeff.values()), [v[j] for j in koeff])
            cons.append(m.addConstr(e >= rhs if sinn == ">" else (e <= rhs if sinn == "<" else e == rhs)))
        m.ModelSense = GRB.MINIMIZE
        m.update()
        return m, v, cons

    # --- Teilprobleme ------------------------------------------------------------------------------------------------
    def _rekursmodell(self, s: int, lp: bool):
        ablage = self._lp if lp else self._rc
        if s not in ablage:
            m, v, cons = self._modell(self.zeilen_rekurs(s, 0, mit_x=False), self.ny, self.q, binaer=not lp)
            ablage[s] = (m, v, cons[self.I.nB:])          # Kapazitätszeilen in der Reihenfolge self.kap
        return ablage[s]

    def _rhs(self, kapz: list, xv: np.ndarray) -> None:
        for r, (t, k) in enumerate(self.kap):
            kapz[r].RHS = float(self.I.R[k]) - sum(a * xv[i] for i, a in self.koppel[t, k].items())

    def Q(self, s: int, xv: np.ndarray) -> float:
        """Exaktes Q_s(x) für ganzzahliges x (Cache über x)."""
        key = tuple(np.round(xv[: self.nx]).astype(int))
        if key in self.qcache[s]:
            return self.qcache[s][key]
        t0 = time.time()
        m, _, kapz = self._rekursmodell(s, lp=False)
        self._rhs(kapz, xv)
        m.optimize()
        self.stat["t_rekurs"] += time.time() - t0
        self.qcache[s][key] = float(m.ObjVal)
        return self.qcache[s][key]

    def benders(self, s: int, xv: np.ndarray) -> tuple[float, float, np.ndarray]:
        """LP-Rekurs bei x: (Wert, Achsenabschnitt, Steigung über alle n Spalten der ersten Stufe)."""
        t0 = time.time()
        m, _, kapz = self._rekursmodell(s, lp=True)
        self._rhs(kapz, xv)
        m.optimize()
        g = np.zeros(self.n)
        for r, (t, k) in enumerate(self.kap):
            pi = kapz[r].Pi
            for i, a in self.koppel[t, k].items():
                g[i] -= a * pi
        val = float(m.ObjVal)
        self.stat["t_lp"] += time.time() - t0
        return val, val - float(g @ xv), g

    def _sbmodell(self, s: int):
        if s not in self._sb:
            zeilen = self.zeilen_erste() + self.zeilen_rekurs(s, self.n, mit_x=True)
            obj = np.concatenate([np.zeros(self.n), self.q])
            m, v, _ = self._modell(zeilen, self.n + self.ny, obj, binaer=True)
            self._sb[s] = (m, v)
        return self._sb[s]

    def sb_achse(self, s: int, g: np.ndarray) -> float:
        """min über X × Rekurs-MILP von qᵀy − gᵀx (strengthened Benders, Zou et al.)."""
        t0 = time.time()
        m, v = self._sbmodell(s)
        for i in range(self.n):
            v[i].Obj = -float(g[i])
        if hasattr(self, "t_ende"):
            m.Params.TimeLimit = max(self.t_ende - time.time(), 1.0)
        m.optimize()
        if m.Status != GRB.OPTIMAL:              # Zeitgrenze: die Schranke bleibt gültig
            self.stat["t_sb"] += time.time() - t0
            return float(m.ObjBound)
        self.stat["t_sb"] += time.time() - t0
        return float(m.ObjVal)

    def stren(self, s: int) -> StrenLP:
        if s not in self._st:
            zeilen = self.zeilen_erste() + self.zeilen_rekurs(s, self.n, mit_x=True)
            if self.les.zielschnitt:
                zeilen.append(({self.n + j: float(self.q[j]) for j in range(self.ny)}, ">", float(self.Lziel[s])))
            ub = np.ones(self.n + self.ny)
            fest = [self.xpos[(j, t)] for (j, t) in self.xidx if len(self.I.fenster(j)) == 1] if self.les.feste else []
            self._st[s] = StrenLP(self.n, self.q, zeilen, ub, self.cut, env=self.env, fest=fest)
        return self._st[s]

    def relu(self, s: int, xv: np.ndarray, Qs: float) -> np.ndarray:
        """Steigung π (über alle n Spalten, 0 außerhalb der Cut-Variablen) des ReLU-Lagrange-Cuts an x̂."""
        t0 = time.time()
        st, pi = self.stren(s), np.zeros(self.n)
        status, pc = st.loese(xv[self.cut], Qs, float(self.LsR[s]))
        pi[self.cut] = pc
        self.stat["stren_" + status] += 1
        self.stat["t_stren"] += time.time() - t0
        return pi

    def lshaped(self, s: int, xv: np.ndarray, Qs: float) -> np.ndarray:
        pi = np.zeros(self.n)
        pi[self.cut] = (Qs - float(self.Ls[s])) * (2.0 * xv[self.cut] - 1.0)
        return pi

    def _schranke(self, art: str) -> np.ndarray | None:
        if art == "analytisch":
            return np.array([self.I.rekurs_untergrenze(s) for s in range(self.I.N)])
        if art == "null":
            return np.zeros(self.I.N)
        assert art == "stern", art
        return None                                     # in vorbereiten()

    def vorbereiten(self) -> None:
        """L_s* = min_{x∈X} Q_s(x) je Szenario, falls Zielschnitt oder 'stern' (vor dem ersten Cut aufrufen)."""
        les = self.les
        if (les.zielschnitt or "stern" in (les.L, les.L_R)) and not hasattr(self, "Lziel"):
            self.Lziel = np.array([self.sb_achse(s, np.zeros(self.n)) for s in range(self.I.N)])
            if self.Ls is None:
                self.Ls = self.Lziel.copy()
            if self.LsR is None:
                self.LsR = self.Lziel.copy()

    # --- Ablauf ------------------------------------------------------------------------------------------------------
    def loese(self, arm: str, zeit: float = 3600.0, log: str | None = None, wurzel_tol: float = 1e-6) -> dict:
        assert arm in ARME
        t_start = time.time()
        I, les, N = self.I, self.les, self.I.N
        self.t_ende = t_start + zeit
        self.vorbereiten()
        ms = gp.Model(env=self.env)
        x = ms.addVars(self.n, lb=0.0, ub=1.0, obj=list(self.c))
        x = [x[i] for i in range(self.n)]
        Lth = self.LsR if arm == "R" else self.Ls          # Masterschranke θ_s ≥ L_s mit dem L des Arms
        if les.multi:
            th = [ms.addVar(lb=float(Lth[s]), obj=float(self.p[s])) for s in range(N)]
        else:
            th = [ms.addVar(lb=float(self.p @ Lth), obj=1.0)]
        for koeff, sinn, rhs in self.zeilen_erste():
            e = gp.LinExpr(list(koeff.values()), [x[j] for j in koeff])
            ms.addConstr(e <= rhs if sinn == "<" else e == rhs)
        ms.ModelSense = GRB.MINIMIZE

        def ausdruck(konst: float, g: np.ndarray) -> gp.LinExpr:
            nz = np.flatnonzero(np.abs(g) > 1e-12)
            return gp.LinExpr([float(g[i]) for i in nz], [x[i] for i in nz]) + konst

        # Wurzel: Benders (Kelley) bis die LP-Relaxation optimal ist (mindestens eine LP-Runde für gültiges ms.ObjVal)
        runden = 0
        while runden == 0 or time.time() - t_start < zeit:
            ms.optimize()
            xv = np.array([v.X for v in x])
            tv = [v.X for v in th]
            werte = [self.benders(s, xv) for s in range(N)]
            neu = 0
            if les.multi:
                for s, (val, konst, g) in enumerate(werte):
                    if tv[s] < val - wurzel_tol * (abs(val) + 1):
                        ms.addConstr(th[s] >= ausdruck(konst, g)); neu += 1
            else:
                val = float(sum(self.p[s] * w[0] for s, w in enumerate(werte)))
                if tv[0] < val - wurzel_tol * (abs(val) + 1):
                    konst = float(sum(self.p[s] * w[1] for s, w in enumerate(werte)))
                    g = sum(self.p[s] * w[2] for s, w in enumerate(werte))
                    ms.addConstr(th[0] >= ausdruck(konst, g)); neu += 1
            runden += 1
            if neu == 0:
                break
        wurzel_lb, wurzel_zeit = float(ms.ObjVal), time.time() - t_start

        # Branch-and-Cut mit Lazy-Callback
        for v in x:
            v.VType = GRB.BINARY
        ms.Params.LazyConstraints = 1
        ms.Params.MIPGap = 1e-4
        ms.Params.TimeLimit = max(zeit - (time.time() - t_start), 1.0)
        if log:
            ms.Params.OutputFlag = 1
            ms.Params.LogToConsole = 0
            ms.Params.LogFile = log

        self.t_ende = t_start + zeit
        self.ub_wahr = float("inf")          # exakt bewertete Lösungen; nach terminate() ist Gurobis ObjVal unsicher

        def cb(model, where):
            if where != GRB.Callback.MIPSOL:
                return
            if time.time() > self.t_ende:      # Gurobi prüft die Zeitgrenze nur zwischen den Callbacks
                model.terminate()
                return
            self.stat["mipsol"] += 1
            xv = np.round(np.array(model.cbGetSolution(x)))
            tv = model.cbGetSolution(th)
            cuts = []                    # je Szenario Liste von (Achsenabschnitt, Steigung) über alle n Spalten
            Qx = [self.Q(s, xv) for s in range(N)]
            self.ub_wahr = min(self.ub_wahr, float(self.c @ xv + self.p @ np.array(Qx)))
            for s in range(N):
                Qs = Qx[s]
                cs = []
                if arm in ("L", "B", "SB"):
                    pi = self.lshaped(s, xv, Qs)
                    cs.append((Qs - float(pi @ xv), pi))
                if arm == "R":
                    pi = self.relu(s, xv, Qs)
                    cs.append((Qs - float(pi @ xv), pi))
                if arm in ("B", "SB") or (arm == "R" and les.r_benders):
                    _, konst, g = self.benders(s, xv)
                    if arm == "SB":
                        konst = self.sb_achse(s, g)
                    cs.append((konst, g))
                cuts.append(cs)
            if les.multi:
                for s in range(N):
                    for konst, g in cuts[s]:
                        if tv[s] < konst + float(g @ xv) - 1e-6 * (abs(tv[s]) + 1):
                            model.cbLazy(th[s] >= ausdruck(konst, g)); self.stat["cuts"] += 1
            else:
                for f in range(len(cuts[0])):   # gleiche Familie über die Szenarien summiert
                    konst = float(sum(self.p[s] * cuts[s][f][0] for s in range(N)))
                    g = sum(self.p[s] * cuts[s][f][1] for s in range(N))
                    if tv[0] < konst + float(g @ xv) - 1e-6 * (abs(tv[0]) + 1):
                        model.cbLazy(th[0] >= ausdruck(konst, g)); self.stat["cuts"] += 1

        ms.optimize(cb)
        # Bei Status 2 sind alle angenommenen Lösungen geprüft; sonst kann die zuletzt angenommene ohne Cut sein
        ub = float(ms.ObjVal) if ms.Status == GRB.OPTIMAL else self.ub_wahr
        lb = float(ms.ObjBound)
        x_opt = [self.xidx[i] for i in range(self.nx) if ms.SolCount > 0 and x[i].X > 0.5]
        return {
            "verfahren": "dx_" + arm, "lesart": asdict(les), "status": int(ms.Status), "ObjVal": ub, "ObjBnd": lb,
            "Luecke": (ub - lb) / abs(lb) if lb not in (0.0, float("-inf")) else float("inf"),
            "TotalTime": time.time() - t_start, "Wurzelzeit": wurzel_zeit, "WurzelLB": wurzel_lb,
            "Wurzelrunden": runden, "Nodes": float(ms.NodeCount), "x": x_opt, **self.stat,
        }
