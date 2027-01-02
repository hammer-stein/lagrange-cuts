"""CFL-S als Wirt im Nachbau-Kern `sslp_wirte` (RLS = `sslp_wirte.cl.rstr_lag`, unverändert).

Notation nach Chen & Luedtke: x ∈ {0,1}^n erste Stufe (Standort i offen), Szenario s mit Transport y_ij >= 0.
    Q_s(x) = min  Σ_ij c_ij y_ij
             s.t. Σ_i y_ij >= d_sj              (Nachfrage)
                  Σ_j y_ij <= u_i x_i           (Kapazität, Kopplung)
Gesamtproblem min f^T x + Σ_s p_s Q_s(x) über Σ_i u_i x_i >= D_max (Gesamtkapazität, erste Stufe).
Daten und Modell genau wie der BDD3-Wirt (`bdd3_cfls.data.load_bodur`: erste 250 Szenarien, d = max(r, 0),
D_max = D_eff; Kopie mit der Gesamtkapazitätszeile wie `bdd3_cfls.models`). Damit ist der Rekurs vollständig: jedes
x mit u^T x >= D_max ist zulässig, Zulässigkeits-Cuts entfallen.

Was der Kern braucht und hier für CFL-S gebaut wird:
- `Szenario.lagrange(π, π0, zeitlimit)`: min π^T x + π0·c^T y über die Kopie {x binär, u^T x >= D_max, y zulässig}.
- `Szenario.benders(x)`: Transport-LP bei x, Steigung g_i = u_i · Dual der Kapazitätszeile i.
- `Master`: wie im Kern, zusätzlich die Gesamtkapazitätszeile (sie gilt auch in der Level-Projektion).
- `branch_and_cut`: nach der Wurzel x binär, Lazy-Callback mit Benders-Cuts (stetiger Rekurs, wie BendersBnC von
  C&L für SNIP), Ziellücke `ziel` (CFL-S-Literatur: 1 %).
"""
from __future__ import annotations

import sys
import time
from dataclasses import dataclass
from pathlib import Path

BDD3 = Path(__file__).resolve().parents[2]
for _p in (BDD3 / "SSLP", BDD3 / "PROX", BDD3 / "CFLS"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import gurobipy as gp  # noqa: E402
import numpy as np  # noqa: E402
from gurobipy import GRB  # noqa: E402

from sslp_wirte import modell as kern  # noqa: E402
from sslp_wirte.benders import Zustand  # noqa: E402


@dataclass(frozen=True)
class InstanzCFLS:
    """Schnittstelle des Kerns (name, m, S, c, p) über einer `bdd3_cfls.data.Instance`."""
    name: str
    roh: object            # bdd3_cfls.data.Instance
    m: int                 # Variablen der ersten Stufe = Standorte (n bei BDD3)
    S: int
    c: np.ndarray          # Öffnungskosten f
    p: np.ndarray

    @classmethod
    def aus(cls, inst) -> "InstanzCFLS":
        return cls(name=inst.instance_id, roh=inst, m=inst.n, S=inst.S, c=np.asarray(inst.f, dtype=float),
                   p=np.asarray(inst.p, dtype=float))

    @classmethod
    def laden(cls, name: str) -> "InstanzCFLS":
        from bdd3_cfls.data import load_bodur, make_synthetic
        if name.startswith(("synthetic:", "synthetic_n")):
            import re
            n, m, S, seed = map(int, re.findall(r"\d+", name))
            return cls.aus(make_synthetic(n=n, m=m, S=S, seed=seed))
        inst, _ = load_bodur(name)
        return cls.aus(inst)

    def szenario_untergrenze(self, s: int) -> float:
        return 0.0

    # ---- Haken des Problem-Adapters (`sslp_wirte.problem`, 19.12.): RLS, NLrb, Orakel, Netz-Vorschlag auf CFL-S
    def zustand_bauen(self, _cls=None, threads: int = 1, f32: bool = False) -> Zustand:
        return zustand(self, threads, SEED)

    def szenario(self, s: int, env: gp.Env, f32: bool = False) -> "Szenario":
        return Szenario(self, s, env)

    def master_bauen(self, env: gp.Env) -> "Master":
        return Master(self, env)

    @property
    def merkmale_modul(self):
        from cfls import merkmale
        return merkmale


SEED = 0      # Gurobi-Seed für Zustände, die der Kern über `Zustand.aufbauen` baut (NLrb); setzt `cfls.auftrag`


class Szenario:
    """Lagrange-Unterproblem (MILP) und Transport-LP eines Szenarios; Modelle bleiben bestehen (Warmstart)."""

    def __init__(self, ic: InstanzCFLS, s: int, env: gp.Env):
        I = ic.roh
        self.inst, self.s = ic, s
        n, m = I.n, I.m
        self.cflach = [float(v) for v in np.asarray(I.c, dtype=float).reshape(-1)]   # Reihenfolge i*m + j
        u = [float(v) for v in I.u]
        # Lagrange-Unterproblem: x, dann y (Reihenfolge wie C&L: erste Stufe vorn)
        md = gp.Model(env=env)
        md.ModelSense = GRB.MINIMIZE
        self.lx = [md.addVar(vtype=GRB.BINARY, obj=float(I.f[i])) for i in range(n)]
        self.ly = [md.addVar(lb=0.0, obj=self.cflach[k]) for k in range(n * m)]
        md.addLConstr(gp.LinExpr(u, self.lx), GRB.GREATER_EQUAL, float(I.D_max))
        for j in range(m):
            md.addLConstr(gp.quicksum(self.ly[i * m + j] for i in range(n)), GRB.GREATER_EQUAL, float(I.d[s, j]))
        for i in range(n):
            md.addLConstr(gp.quicksum(self.ly[i * m:(i + 1) * m]) - u[i] * self.lx[i], GRB.LESS_EQUAL, 0.0)
        md.update()
        self.lagr = md
        # Transport-LP (rechte Seite der Kapazität = u·x)
        lp = gp.Model(env=env)
        lp.ModelSense = GRB.MINIMIZE
        y = [lp.addVar(lb=0.0, obj=self.cflach[k]) for k in range(n * m)]
        for j in range(m):
            lp.addLConstr(gp.quicksum(y[i * m + j] for i in range(n)), GRB.GREATER_EQUAL, float(I.d[s, j]))
        self.lp_kap = [lp.addLConstr(gp.quicksum(y[i * m:(i + 1) * m]), GRB.LESS_EQUAL, u[i]) for i in range(n)]
        lp.update()
        self.lp = lp
        self.u = np.asarray(u)

    def _yobj(self, werte) -> float:
        a = 0.0
        for cv, yv in zip(self.cflach, werte):
            a += cv * yv
        return a

    def lagrange(self, pi: np.ndarray, pi0: float, zeitlimit: float) -> kern.Unterergebnis:
        md, n = self.lagr, self.inst.m
        md.Params.TimeLimit = max(zeitlimit, 0.0)
        md.setAttr("Obj", self.lx, [float(v) for v in pi])
        md.setAttr("Obj", self.ly, [pi0 * v for v in self.cflach])
        md.optimize()
        if md.SolCount == 0:
            raise RuntimeError(f"Lagrange-Unterproblem s={self.s}: keine Lösung (Status {md.Status})")
        x = np.rint(np.asarray(md.getAttr("X", self.lx), dtype=float))
        erg = kern.Unterergebnis(wert=md.ObjVal, schranke=md.ObjBound, x=x, yobj=self._yobj(md.getAttr("X", self.ly)),
                                 status=md.Status, zeit=md.Runtime)
        alle = md.getVars()
        for k in range(1, md.SolCount):
            md.Params.SolutionNumber = k
            xn = md.getAttr("Xn", alle)
            erg.pool.append((np.rint(np.asarray(xn[:n], dtype=float)), self._yobj(xn[n:])))
        if pi0 < 1e-4:                 # wie C&L: yobj bei kaum gewichtetem Rekurs exakt nachrechnen
            erg.yobj = self.rekurs_exakt(x)
            erg.wert = sum(float(pi[j]) * float(x[j]) for j in range(n)) + pi0 * erg.yobj
        return erg

    def rekurs_exakt(self, x: np.ndarray, zeitlimit: float = float("inf")) -> float:
        """Q_s(x) (stetiger Rekurs: das Transport-LP ist exakt)."""
        return self.benders(x)[0]

    def benders(self, x: np.ndarray) -> tuple[float, float, np.ndarray]:
        self.lp.setAttr("RHS", self.lp_kap, [float(self.u[i] * x[i]) for i in range(len(self.lp_kap))])
        self.lp.optimize()
        if self.lp.Status in (GRB.INFEASIBLE, GRB.INF_OR_UNBD) and np.min(x) < 0.0:
            # 02.01.2027: x aus Master/Projektion um einen Rundungsrest negativ -> Kapazität < 0, LP unzulässig. Dann (und
            # nur dann) einmal neu bei max(x, 0); der Cut wird dort gebildet und bleibt gültig. Echte Unterdeckung fällt weiter auf.
            x = np.maximum(x, 0.0)
            self.lp.setAttr("RHS", self.lp_kap, [float(self.u[i] * x[i]) for i in range(len(self.lp_kap))])
            self.lp.optimize()
        if self.lp.Status != GRB.OPTIMAL:
            raise RuntimeError(f"Transport-LP s={self.s}: Status {self.lp.Status}")
        g = self.u * np.asarray(self.lp.getAttr("Pi", self.lp_kap), dtype=float)
        wert = self.lp.ObjVal
        return wert, wert - sum(float(g[j]) * float(x[j]) for j in range(len(g))), g


class Master(kern.Master):
    """Master des Kerns mit der Gesamtkapazitätszeile u^T x >= D_max."""

    def __init__(self, ic: InstanzCFLS, env: gp.Env):
        super().__init__(ic, env)
        I = ic.roh
        self.kap = self.md.addLConstr(gp.LinExpr([float(v) for v in I.u], self.x), GRB.GREATER_EQUAL, float(I.D_max))
        self.md.update()


def zustand(ic: InstanzCFLS, threads: int = 1, seed: int = 0) -> Zustand:
    """Wie `Zustand.aufbauen`, mit den CFL-S-Modellen; `seed` = Gurobi-Seed aller Modelle."""
    t0 = time.time()
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.setParam("Threads", threads)
    env.setParam("Seed", seed)
    env.start()
    z = Zustand(inst=ic, env=env, master=Master(ic, env), szen=[Szenario(ic, s, env) for s in range(ic.S)],
                steigungen=[[] for _ in range(ic.S)])
    z._startrunde()
    z.aufbauzeit = time.time() - t0
    return z


def branch_and_cut(z: Zustand, zeitlimit: float, ziel: float = 0.01, tol: float = 1e-6, log: str = "",
                   speicher_gb: float = 8.0) -> dict:
    """B&C auf dem Master mit allen Wurzel-Cuts; Lazy-Callback mit Benders-Cuts an jeder neuen Lösung (MIPSOL).

    Gurobi-Parameter wie C&L (Heuristics 0, LazyConstraints 1), dazu MIPGap = ziel. Die obere Schranke wird an jeder
    Kandidatenlösung exakt bewertet (`ub_exakt`); sie gilt auch, wenn das Zeitlimit den Lauf mitten im Baum beendet."""
    ic, ms = z.inst, z.master
    md = ms.md
    t0 = time.time()
    for v in ms.x:
        v.VType = GRB.BINARY
    md.Params.LazyConstraints = 1
    md.Params.Heuristics = 0.0
    md.Params.MIPGap = ziel
    md.Params.TimeLimit = max(zeitlimit, 0.0)
    md.Params.SoftMemLimit = speicher_gb
    if log:
        md.Params.LogFile = log
        md.Params.OutputFlag = 1
        md.Params.LogToConsole = 0
    st = dict(mipsol=0, cuts=0, t_lp=0.0, ub_exakt=float("inf"), x_ub=None)
    c, p = ic.c, ic.p

    def cb(model, where):
        if where != GRB.Callback.MIPSOL:
            return
        if time.time() - t0 >= zeitlimit:
            model.terminate()
            return
        st["mipsol"] += 1
        x = np.rint(np.asarray(model.cbGetSolution(ms.x), dtype=float))
        th = model.cbGetSolution(ms.theta)
        ub = float(c @ x)
        for s, sz in enumerate(z.szen):
            tl = time.time()
            wert, const, g = sz.benders(x)
            st["t_lp"] += time.time() - tl
            ub += float(p[s]) * wert
            if th[s] < wert - tol * (abs(th[s]) + 1):
                model.cbLazy(ms.theta[s] - gp.LinExpr([float(v) for v in g], ms.x) >= const)
                st["cuts"] += 1
        if ub < st["ub_exakt"]:
            st["ub_exakt"], st["x_ub"] = ub, x.tolist()

    md.optimize(cb)
    loesung = md.SolCount > 0
    return dict(status=int(md.Status), optimal=md.Status == GRB.OPTIMAL, wert=md.ObjVal if loesung else None,
                schranke=md.ObjBound, knoten=int(md.NodeCount), zeit=time.time() - t0, mipsol=st["mipsol"],
                cuts=st["cuts"], t_lp=st["t_lp"], ub_exakt=st["ub_exakt"], x_ub=st["x_ub"],
                luecke=(md.ObjVal - md.ObjBound) / max(abs(md.ObjVal), 1e-10) if loesung else None)


def cuts_speichern(z: Zustand, datei: Path) -> None:
    """Protokoll aller Masterzeilen a·θ_s + bᵀx >= rhs (Art 0 Benders, 1 Lagrange) für spätere Auswertungen."""
    cuts = z.master.cuts
    np.savez_compressed(datei, s=np.array([k[0] for k in cuts], dtype=np.int32),
                        art=np.array([k[1] for k in cuts], dtype=np.int8), a=np.array([k[2] for k in cuts]),
                        b=np.array([k[3] for k in cuts]).reshape(len(cuts), -1), rhs=np.array([k[4] for k in cuts]))


def rls(ic: InstanzCFLS, zeit: float, ziel: float = 0.01, threads: int = 1, ordner: Path | None = None,
        seed: int = 0, K: int = 10, delta: float = 0.5) -> dict:
    """RLS (C&L 2022): RstrMIP mit Basis K und Schritt δ, Frühabbruch, dann B&C mit dem Rest der Zeit.
    K = 10, δ = 0,5 ist LBC wie auf SSLP (Kandidat R1), K = 20 wie auf SNIP (R2)."""
    from sslp_wirte.cl import KonfigCL, rstr_lag
    t0 = time.time()
    z = zustand(ic, threads, seed)
    k = KonfigCL(K=K, delta=delta, zeitlimit=zeit, mip=True, newn=True, early=True, threads=threads)
    w = rstr_lag(ic, k, ausgabe=None if ordner is None else ordner / "wurzel", zustand=z)
    return _abschluss(ic, z, w, "RLS", k.name(), t0, zeit, ziel, seed, ordner)


def nlrb(ic: InstanzCFLS, name: str, zeit: float, ziel: float = 0.01, ordner: Path | None = None, seed: int = 0,
         modell: dict | None = None) -> dict:
    """NLrb (Bauform C, `reihung/wirt.py`) bis zur Paper-Regel, dann B&C mit dem Rest der Zeit (Wandzeit).
    modell = {"netz_art", "modell"} (Pfad zur npz) → Netz-Vorschlag auf der Wirtsuhr; None → Orakel-Vorschlag
    (λ*, σ = 0, Uhr ohne Orakel; nur Speicherprobe und Rauchtest, kein Verfahren)."""
    from reihung.lauf import WAND_MAX, konfig
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte import benders
    global SEED
    SEED = seed
    t0 = time.time()
    kw = konfig("reih_zent_b0.05_s0.1", zeit)
    kw.update(orakel_sigma=0.0, paper_stopp=True, threads=1)
    if modell is not None:
        from netz_sslp.netz13_online import NetzVorschlag
        kw.update(vorschlag_uhr=True, wand_max=WAND_MAX)
        v = NetzVorschlag(ic, modell["netz_art"], Path(modell["modell"]), None, None, None)
    else:
        from reihung.orakel_r import OrakelR
        kw.update(orakel_pool=1, orakel_budget=min(120.0, zeit), wand_max=zeit)
        v = OrakelR(name, pool=1, budget=120.0)
    k = KonfigR(**kw)
    gebaut = []
    alt = benders.Zustand.aufbauen.__func__

    def mitschreiben(cls, *a, **kwa):
        z = alt(cls, *a, **kwa)
        gebaut.append(z)
        if hasattr(v, "z"):
            v.z = z
            werte = z.master.werte

            def werte_mit_anker():                 # wie NetzVorschlag.einhaengen
                v.n_anker, v.master_wert = len(z.master.cuts), float(z.master.md.ObjVal)
                return werte()
            z.master.werte = werte_mit_anker
        return z
    benders.Zustand.aufbauen = classmethod(mitschreiben)
    try:
        w = reihung_lag(ic, k, v, ausgabe=None if ordner is None else ordner / "wurzel")
    finally:
        benders.Zustand.aufbauen = classmethod(alt)
        if hasattr(v, "ex"):
            v.ex.shutdown()
    erg = _abschluss(ic, gebaut[0], w, "NLrb", k.name() + ("" if modell is None else "_netz"), t0, zeit, ziel, seed,
                     ordner)
    erg["vorschlag"] = dict(art="orakel" if modell is None else modell["netz_art"],
                            zeit=float(getattr(v, "zeit", 0.0)), aufrufe=int(getattr(v, "aufrufe", 0)),
                            gekappt=int(getattr(v, "gekappt", 0)))
    return erg


def _abschluss(ic, z: Zustand, w: dict, verfahren: str, konfig: str, t0: float, zeit: float, ziel: float, seed: int,
               ordner: Path | None) -> dict:
    t_wurzel = time.time() - t0
    if ordner is not None:
        cuts_speichern(z, ordner / "cuts.npz")
    b = branch_and_cut(z, zeit - t_wurzel, ziel=ziel, log="" if ordner is None else str(ordner / "bnc.log"))
    return dict(instanz=ic.name, verfahren=verfahren, konfig=konfig, ziel=ziel, seed=seed, lp_schranke=w["lp_schranke"],
                lp_zeit=z.aufbauzeit + float(w["schranken_zeit"][0]), wurzel_lb=w["lb"], wurzel_zeit=t_wurzel,
                aufbauzeit=z.aufbauzeit, runden=w["runden"], abbruch=w["abbruch"], verlauf=w["verlauf"], bnc=b,
                gesamtzeit=time.time() - t0, n_cuts=len(z.master.cuts))
