"""FMCND als Wirt im Nachbau-Kern `sslp_wirte` (RLS = `sslp_wirte.cl.rstr_lag`, unverändert).

Notation nach Chen & Luedtke: x ∈ {0,1}^m erste Stufe (Kante a offen, m = |A|), Szenario s mit Fluss f_ak >= 0.
    Q_s(x) = min  Σ_ak c_a f_ak
             s.t. Flusserhaltung je Knoten und Gut k (Nachfrage d_sk von O(k) nach D(k))
                  Σ_k f_ak <= u_a x_a                (Kapazität, Kopplung)
                  f_ak <= d_sk                       (gültige Schranke, wie BDD3-Wirt `fmcnd.modell`)
Gesamtproblem min f^T x + Σ_s p_s Q_s(x) (Anhang D.1 Rahmaniani et al. 2020, ohne starke Ungleichungen, R1).

Unterschied zu SSLP und CFL-S: Der Rekurs ist **nicht vollständig**. Darum hier, und nur hier, gegenüber dem Kern:
- Zulässigkeits-Cuts (klassisch, Phase-1-LP mit künstlichen Variablen an den Flusszeilen, wie der BDD3-Wirt):
  v_s(x̂) + g_fᵀ(x − x̂) <= 0, als Masterzeile 0·θ_s − g_fᵀx >= v_s(x̂) − g_fᵀx̂ (Art 2 im Protokoll).
- `FZustand` (Unterklasse von `Zustand`): Startrunde bei x = 1 (alle Kanten offen, zulässig) statt beim Master mit
  Ziel 0 (dort wäre x = 0 unzulässig); Level-Methode mit Zulässigkeits-Cuts, solange UB = ∞ ohne Projektion
  (Versuchspunkt = Master-LP-Punkt). Sobald UB endlich ist, wörtlich wie der Kern.
- Lagrange-Unterproblem über die Kopie {x binär, Fluss zulässig}: immer lösbar (x = 1), Cuts gültig für Q_s.
- B&C: an jeder Kandidatenlösung zuerst Zulässigkeit je Szenario (Lazy-Zulässigkeits-Cut), sonst Benders-Cut.
"""
from __future__ import annotations

import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path

BDD3 = Path(__file__).resolve().parents[2]
if str(BDD3 / "SSLP") not in sys.path:
    sys.path.insert(0, str(BDD3 / "SSLP"))

import gurobipy as gp  # noqa: E402
import numpy as np  # noqa: E402
from gurobipy import GRB  # noqa: E402

from sslp_wirte import modell as kern  # noqa: E402
from sslp_wirte.benders import Zustand  # noqa: E402

from .daten import Instanz, laden  # noqa: E402

FEAS_TOL = 1e-7


class OrakelZeitlimit(RuntimeError):
    """Das Orakel hat bis zum Zeitlimit keinen zulässigen Punkt gefunden."""


@dataclass(frozen=True)
class InstanzF:
    """Schnittstelle des Kerns (name, m, S, c, p) über einer `fmcnd.daten.Instanz`."""
    name: str
    roh: Instanz
    m: int
    S: int
    c: np.ndarray
    p: np.ndarray

    def zustand_bauen(self, _cls=None, threads: int = 1, f32: bool = False):   # Aufruf aus benders.Zustand.aufbauen
        if f32:
            raise ValueError("FMCND verwendet float64")
        return zustand(self, threads)

    def szenario(self, s: int, env, f32: bool = False):
        if f32:
            raise ValueError("FMCND verwendet float64")
        return Szenario(self, s, env)

    def szenario_untergrenze(self, s: int) -> float:
        return 0.0

    @property
    def merkmale_modul(self):
        from . import merkmale
        return merkmale

    @classmethod
    def aus(cls, I: Instanz) -> "InstanzF":
        return cls(name=I.name, roh=I, m=I.A, S=I.S, c=np.asarray(I.fixkosten, float), p=np.asarray(I.p, float))

    @classmethod
    def laden(cls, name: str) -> "InstanzF":
        """'r04.5-c0-s16' (Netz.Verhältnis-cKorrelation-sSzenarien)."""
        netz_v, korr, sz = name.split("-")
        netz, v = netz_v.split(".")
        return cls.aus(laden(netz, int(v), korr[1:], int(sz[1:])))


def _flusszeilen(md: gp.Model, I: Instanz, s: int, f: list[list[gp.Var]], kuenstlich: bool):
    """Flusserhaltung je (Gut, Knoten); mit `kuenstlich` je Zeile p − n (Ziel 1). Gibt die künstlichen Variablen."""
    aus = [[a for a in range(I.A) if I.fuss[a] == i] for i in range(I.n_knoten)]
    ein = [[a for a in range(I.A) if I.kopf[a] == i] for i in range(I.n_knoten)]
    kv = []
    for k in range(I.K):
        for i in range(I.n_knoten):
            rhs = I.d[s, k] if i == I.ursprung[k] else (-I.d[s, k] if i == I.ziel[k] else 0.0)
            e = gp.quicksum(f[a][k] for a in aus[i]) - gp.quicksum(f[a][k] for a in ein[i])
            if kuenstlich:
                p, n = md.addVar(lb=0.0, obj=1.0), md.addVar(lb=0.0, obj=1.0)
                e = e + p - n
                kv += [p, n]
            md.addLConstr(e, GRB.EQUAL, float(rhs))
    return kv


class Szenario:
    """Lagrange-Unterproblem (MILP), Rekurs-LP und Zulässigkeits-LP eines Szenarios (Modelle bleiben bestehen)."""

    def __init__(self, ic: InstanzF, s: int, env: gp.Env):
        I = ic.roh
        self.inst, self.s = ic, s
        A, K = I.A, I.K
        self.u = np.asarray(I.kapazitaet, float)
        self.cflach = [float(I.flusskosten[a]) for a in range(A) for k in range(K)]     # Reihenfolge a*K + k
        ub = [float(I.d[s, k]) for a in range(A) for k in range(K)]
        # Lagrange-Unterproblem: x (Kopie), dann f (erste Stufe vorn wie C&L)
        md = gp.Model(env=env)
        md.ModelSense = GRB.MINIMIZE
        self.lx = [md.addVar(vtype=GRB.BINARY, obj=float(ic.c[a])) for a in range(A)]
        self.lf = [md.addVar(lb=0.0, ub=ub[i], obj=self.cflach[i]) for i in range(A * K)]
        f2 = [self.lf[a * K:(a + 1) * K] for a in range(A)]
        _flusszeilen(md, I, s, f2, False)
        for a in range(A):
            md.addLConstr(gp.quicksum(f2[a]) - float(self.u[a]) * self.lx[a], GRB.LESS_EQUAL, 0.0)
        md.update()
        self.lagr = md
        # Rekurs-LP (rechte Seite der Kapazität = u·x)
        self.lp, self.lp_kap = self._lp(env, I, s, ub, False)
        # Zulässigkeits-LP: Fluss ohne Kosten, künstliche Variablen an den Flusszeilen
        self.fe, self.fe_kap = self._lp(env, I, s, ub, True)

    def _lp(self, env, I, s, ub, kuenstlich):
        A, K = I.A, I.K
        lp = gp.Model(env=env)
        lp.ModelSense = GRB.MINIMIZE
        f = [lp.addVar(lb=0.0, ub=ub[i], obj=0.0 if kuenstlich else self.cflach[i]) for i in range(A * K)]
        f2 = [f[a * K:(a + 1) * K] for a in range(A)]
        _flusszeilen(lp, I, s, f2, kuenstlich)
        kap = [lp.addLConstr(gp.quicksum(f2[a]), GRB.LESS_EQUAL, float(self.u[a])) for a in range(A)]
        lp.update()
        return lp, kap

    def _yobj(self, werte) -> float:
        a = 0.0
        for cv, fv in zip(self.cflach, werte):
            a += cv * fv
        return a

    def lagrange(self, pi: np.ndarray, pi0: float, zeitlimit: float) -> kern.Unterergebnis:
        md, m = self.lagr, self.inst.m
        md.Params.TimeLimit = max(zeitlimit, 0.0)
        md.setAttr("Obj", self.lx, [float(v) for v in pi])
        md.setAttr("Obj", self.lf, [pi0 * v for v in self.cflach])
        md.optimize()
        if md.SolCount == 0:
            if md.Status == GRB.TIME_LIMIT:
                raise OrakelZeitlimit(f"Lagrange-Unterproblem s={self.s}: Zeitlimit ohne Lösung")
            raise RuntimeError(f"Lagrange-Unterproblem s={self.s}: keine Lösung (Status {md.Status})")
        x = np.rint(np.asarray(md.getAttr("X", self.lx), dtype=float))
        erg = kern.Unterergebnis(wert=md.ObjVal, schranke=md.ObjBound, x=x, yobj=self._yobj(md.getAttr("X", self.lf)),
                                 status=md.Status, zeit=md.Runtime)
        alle = md.getVars()
        for k in range(1, md.SolCount):
            md.Params.SolutionNumber = k
            xn = md.getAttr("Xn", alle)
            erg.pool.append((np.rint(np.asarray(xn[:m], dtype=float)), self._yobj(xn[m:])))
        if pi0 < 1e-4:                 # wie C&L: yobj bei kaum gewichtetem Rekurs exakt nachrechnen
            erg.yobj = self.rekurs_exakt(x)
            erg.wert = sum(float(pi[j]) * float(x[j]) for j in range(m)) + pi0 * erg.yobj
        return erg

    def _rhs(self, kap, x) -> None:
        for a, zeile in enumerate(kap):
            zeile.RHS = float(self.u[a] * x[a])

    def zulaessig(self, x: np.ndarray) -> tuple[bool, float, float, np.ndarray]:
        """(zulässig, v, const, g) mit v = min Σ künstliche bei x; Cut gᵀx' + const <= 0, also −gᵀx' >= const."""
        self._rhs(self.fe_kap, x)
        self.fe.optimize()
        if self.fe.Status != GRB.OPTIMAL:
            raise RuntimeError(f"Zulässigkeits-LP s={self.s}: Status {self.fe.Status}")
        v = self.fe.ObjVal
        g = self.u * np.asarray(self.fe.getAttr("Pi", self.fe_kap), dtype=float)
        const = v - sum(float(g[j]) * float(x[j]) for j in range(len(g)))
        return v <= FEAS_TOL, v, const, g

    def rekurs_exakt(self, x: np.ndarray, zeitlimit: float = float("inf")) -> float:
        """Q_s(x) (stetiger Rekurs: das LP ist exakt); ∞, wenn x unzulässig."""
        self._rhs(self.lp_kap, x)
        self.lp.optimize()
        if self.lp.Status == GRB.INFEASIBLE or self.lp.Status == GRB.INF_OR_UNBD:
            return float("inf")
        if self.lp.Status != GRB.OPTIMAL:
            raise RuntimeError(f"Rekurs-LP s={self.s}: Status {self.lp.Status}")
        return self.lp.ObjVal

    def benders(self, x: np.ndarray) -> tuple[float, float, np.ndarray]:
        """LP-Rekurs bei zulässigem x: (Wert, const, g) mit Q_s(x') >= const + gᵀx' (für zulässige x')."""
        self._rhs(self.lp_kap, x)
        self.lp.optimize()
        if self.lp.Status != GRB.OPTIMAL:
            raise RuntimeError(f"Rekurs-LP s={self.s}: Status {self.lp.Status} (x unzulässig?)")
        g = self.u * np.asarray(self.lp.getAttr("Pi", self.lp_kap), dtype=float)
        wert = self.lp.ObjVal
        return wert, wert - sum(float(g[j]) * float(x[j]) for j in range(len(g))), g


class Master(kern.Master):
    """Master des Kerns mit Zulässigkeits-Cuts (Art 2 im Protokoll)."""

    def zul_cut(self, s: int, const: float, g: np.ndarray) -> gp.Constr:
        """−gᵀx >= const."""
        b = -np.asarray(g, dtype=float)
        self.cuts.append((s, 2, 0.0, b.copy(), float(const)))
        return self.md.addLConstr(kern._lin(b, self.x), GRB.GREATER_EQUAL, float(const))


class FZustand(Zustand):
    """Zustand des Kerns mit Zulässigkeits-Cuts in Startrunde und Level-Methode (siehe Modulkopf)."""
    n_zul: int = 0

    def pruefe(self, s: int, x: np.ndarray, tol_feas: float = FEAS_TOL) -> bool:
        """Zulässigkeit von x in s; bei Unzulässigkeit Zulässigkeits-Cut in den Master. Gibt zulässig zurück."""
        ok, v, const, g = self.szen[s].zulaessig(x)
        if not ok:
            self.master.zul_cut(s, const, g)
            self.n_zul += 1
            self.n_cuts += 1
        return ok

    def _startrunde(self) -> None:
        x = np.ones(self.inst.m)
        self.master.ziel_setzen()
        for s, sz in enumerate(self.szen):
            _, const, g = sz.benders(x)
            self.master.benders_cut(s, const, g)
            self.steigungen[s].append(g)
            self.n_cuts += 1
        self.master.loesen()

    def benders_level(self, tol: float = 1e-4, zeitlimit: float = 3600.0) -> dict:
        """Kern-Level-Methode; Versuchspunkte, die in einem Szenario unzulässig sind, geben dort einen
        Zulässigkeits-Cut statt eines Benders-Cuts. Solange UB = ∞: nächster Versuchspunkt = Master-LP-Punkt."""
        t0 = time.time()
        frist = min(t0 + zeitlimit, getattr(self, "benders_frist", math.inf))
        inst, ms = self.inst, self.master
        c, p = inst.c, inst.p
        lb, x, theta = ms.loesen()
        ub, it, weiter, x_alt, neu = float("inf"), 0, True, None, 0
        while weiter and time.time() < frist:
            it += 1
            weiter = False
            wert_x, zul, neu_runde = float(c @ x), True, 0
            for s, sz in enumerate(self.szen):
                if not self.pruefe(s, x):
                    zul, neu_runde = False, neu_runde + 1
                    continue
                wert, const, g = sz.benders(x)
                if theta[s] < wert - tol * (abs(theta[s]) + 1):
                    ms.benders_cut(s, const, g)
                    self.steigungen[s].append(g)
                    self.n_cuts += 1
                    neu_runde += 1
                wert_x = wert_x + p[s] * wert
            neu += neu_runde
            lb, x_lp, theta = ms.loesen()
            if zul:
                ub = min(ub, wert_x)
            if not math.isfinite(ub):
                if neu_runde:                      # noch kein zulässiger Punkt: Master-LP-Punkt prüfen
                    weiter, x_alt, x = True, x.copy(), x_lp
                continue
            if ub > lb + tol * (abs(lb) + 1) and (it == 1 or x_alt is None or np.abs(x - x_alt).sum() > 1e-5
                                                  or neu_runde):
                weiter = True
                x_alt = x.copy()
                if time.time() >= frist:
                    break
                x = ms.projektion(x, lb + 0.3 * (ub - lb))
        # Die Projektion setzt das lineare Ziel zurück und invalidiert ObjVal.
        # Bei Ablauf zwischen Projektion und nächster Runde den LP-Stand wiederherstellen.
        if ms.md.Status == GRB.LOADED:
            lb, _, _ = ms.loesen()
        if not hasattr(self, "lp_schranke"):
            self.lp_schranke = lb
        return {"iterationen": it, "zeit": time.time() - t0, "lb": lb, "ub": ub, "neue_cuts": neu}


def zustand(ic: InstanzF, threads: int = 1, seed: int = 0) -> FZustand:
    t0 = time.time()
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.setParam("Threads", threads)
    env.setParam("Seed", seed)
    env.start()
    z = FZustand(inst=ic, env=env, master=Master(ic, env), szen=[Szenario(ic, s, env) for s in range(ic.S)],
                 steigungen=[[] for _ in range(ic.S)])
    z._startrunde()
    z.aufbauzeit = time.time() - t0
    return z


def branch_and_cut(z: FZustand, zeitlimit: float, ziel: float = 0.01, tol: float = 1e-6, log: str = "",
                   speicher_gb: float = 8.0) -> dict:
    """B&C auf dem Master mit allen Wurzel-Cuts; Lazy-Callback je Kandidat: Zulässigkeits-Cut je unzulässigem
    Szenario, sonst Benders-Cut bei Verletzung. Gurobi-Parameter wie C&L (Heuristics 0), MIPGap = ziel.
    `ub_exakt` = beste exakt bewertete zulässige Lösung."""
    ic, ms = z.inst, z.master
    md = ms.md
    t0 = time.time()
    for v in ms.x:
        v.VType = GRB.BINARY
    md.Params.LazyConstraints = 1
    md.Params.Heuristics = 0.0
    md.Params.MIPGap = ziel
    md.Params.TimeLimit = max(zeitlimit, 1.0)
    md.Params.SoftMemLimit = speicher_gb
    if log:
        md.Params.LogFile = log
        md.Params.OutputFlag = 1
        md.Params.LogToConsole = 0
    st = dict(mipsol=0, cuts=0, zul_cuts=0, t_lp=0.0, ub_exakt=float("inf"), x_ub=None)
    c, p = ic.c, ic.p

    def cb(model, where):
        if where != GRB.Callback.MIPSOL:
            return
        st["mipsol"] += 1
        x = np.rint(np.asarray(model.cbGetSolution(ms.x), dtype=float))
        th = model.cbGetSolution(ms.theta)
        ub, zul = float(c @ x), True
        for s, sz in enumerate(z.szen):
            tl = time.time()
            ok, _, const, g = sz.zulaessig(x)
            if not ok:
                st["t_lp"] += time.time() - tl
                model.cbLazy(-gp.LinExpr([float(v) for v in g], ms.x) >= const)
                st["zul_cuts"] += 1
                zul = False
                continue
            wert, const, g = sz.benders(x)
            st["t_lp"] += time.time() - tl
            ub += float(p[s]) * wert
            if th[s] < wert - tol * (abs(th[s]) + 1):
                model.cbLazy(ms.theta[s] - gp.LinExpr([float(v) for v in g], ms.x) >= const)
                st["cuts"] += 1
        if zul and ub < st["ub_exakt"]:
            st["ub_exakt"], st["x_ub"] = ub, x.tolist()

    md.optimize(cb)
    loesung = md.SolCount > 0
    return dict(status=int(md.Status), optimal=md.Status == GRB.OPTIMAL, wert=md.ObjVal if loesung else None,
                schranke=md.ObjBound, knoten=int(md.NodeCount), zeit=time.time() - t0, mipsol=st["mipsol"],
                cuts=st["cuts"], zul_cuts=st["zul_cuts"], t_lp=st["t_lp"], ub_exakt=st["ub_exakt"],
                x_ub=st["x_ub"],
                luecke=(md.ObjVal - md.ObjBound) / max(abs(md.ObjVal), 1e-10) if loesung else None)


def cuts_speichern(z: FZustand, datei: Path) -> None:
    """Alle Masterzeilen a·θ_s + bᵀx >= rhs (Art 0 Benders, 1 Lagrange, 2 Zulässigkeit)."""
    cuts = z.master.cuts
    np.savez_compressed(datei, s=np.array([k[0] for k in cuts], dtype=np.int32),
                        art=np.array([k[1] for k in cuts], dtype=np.int8), a=np.array([k[2] for k in cuts]),
                        b=np.array([k[3] for k in cuts]).reshape(len(cuts), -1), rhs=np.array([k[4] for k in cuts]))


def rls(ic: InstanzF, zeit: float, ziel: float = 0.01, threads: int = 1, ordner: Path | None = None,
        seed: int = 0, K: int = 10, delta: float = 0.5, early: bool = True, wurzel_zeit: float | None = None) -> dict:
    """RLS wie LBC bei C&L (RstrMIP, δ = 0,5, K = 10, Frühabbruch), dann B&C mit dem Rest der Zeit.
    K, δ, early und `wurzel_zeit` (Wurzellimit, Standard = zeit) sind die Achsen der Eichung (S2)."""
    from sslp_wirte.cl import KonfigCL, rstr_lag
    t0 = time.time()
    z = zustand(ic, threads, seed)
    wurzelbudget = min(zeit, wurzel_zeit) if wurzel_zeit is not None else zeit
    z.benders_frist = t0 + wurzelbudget
    k = KonfigCL(K=K, delta=delta, zeitlimit=max(z.benders_frist - time.time(), 0.0), mip=True, newn=True, early=early,
                 threads=threads)
    try:
        w = rstr_lag(ic, k, ausgabe=None if ordner is None else ordner / "wurzel", zustand=z)
    except OrakelZeitlimit:
        # Der aktuelle Master enthält ausschließlich bereits zertifizierte Cuts.
        lb, _, _ = z.master.loesen()
        w = dict(lp_schranke=z.lp_schranke, lb=lb, runden=0, abbruch="zeit", verlauf=[])
    t_wurzel = time.time() - t0
    if ordner is not None:
        cuts_speichern(z, ordner / "cuts.npz")
    rest = zeit - t_wurzel
    if rest > 0:
        b = branch_and_cut(z, rest, ziel=ziel, log="" if ordner is None else str(ordner / "bnc.log"))
    else:
        b = dict(status=GRB.TIME_LIMIT, optimal=False, schranke=w["lb"], ub_exakt=None, knoten=0, zeit=0.0)

    return dict(instanz=ic.name, verfahren="RLS", konfig=k.name(), ziel=ziel, seed=seed, lp_schranke=w["lp_schranke"],
                wurzel_lb=w["lb"], wurzel_zeit=t_wurzel, aufbauzeit=z.aufbauzeit, runden=w["runden"],
                abbruch=w["abbruch"], verlauf=w["verlauf"], bnc=b, gesamtzeit=time.time() - t0,
                n_cuts=len(z.master.cuts), n_zul=z.n_zul)
