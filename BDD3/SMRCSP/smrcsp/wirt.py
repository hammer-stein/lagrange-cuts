"""SMRCSP als Wirt im Nachbau-Kern `sslp_wirte` (Paket C, 22.12.2026). RLS = `sslp_wirte.cl.rstr_lag`, NLrb =
`reihung.wirt.reihung_lag`, beide unverändert; hier stehen nur die problemabhängigen Modelle.

Notation nach Chen & Luedtke: erste Stufe x = (x_jt, z_tk) ∈ {0,1}^m, m = |x| + |z| (x zuerst, Reihenfolge wie
`cl_klasse.SMRCSPinst`); Szenario s mit Bietjobs y_bt und Erweiterung u_tk (binär, vollständiger Rekurs, Q_s ≥ 0).
Kopplung nur über x in den Kapazitätszeilen t ∈ T0+1..T+T0; z steht nur in der ersten Stufe (Entscheid E1: z bleibt
in der Kopie, wie im C&L-Original).

Modelle und Reihenfolgen genau wie `cl_klasse.SMRCSPinst` (Prüfung [K4]: Nachbau gegen C&L-Original):
- `Szenario.lagr` = `scensub[s]`: x (binär) mit den Nebenbedingungen der ersten Stufe, dann y, u, Zuordnungs- und
  Kapazitätszeilen mit x;
- `Szenario.rc` = `scenrc[s]` (Rekurs-MILP, x in der rechten Seite), `Szenario.lp` = dessen LP-Relaxierung, vor jeder
  Lösung zurückgesetzt (C&L baut sie mit `relax()` jedes Mal neu);
- `Master`: Kern-Master (θ vor x ∈ [0,1]^m) plus Nebenbedingungen der ersten Stufe (gelten auch in der Level-Projektion);
- `branch_and_cut`: wie `SMRCSPinst.BendersBnC` (Integer-L-Shaped über x mit Untergrenze aus der Instanz, dazu
  Benders, Lazy-Callback an MIPSOL, Heuristics 0); obere Schranke an jeder Kandidatenlösung exakt bewertet.
"""
from __future__ import annotations

import re
import sys
import time
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

BDD3 = Path(__file__).resolve().parents[2]
for _p in (BDD3 / "SSLP", BDD3 / "SMRCSP"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import gurobipy as gp  # noqa: E402
import numpy as np  # noqa: E402
from gurobipy import GRB, quicksum  # noqa: E402

from sslp_wirte import modell as kern  # noqa: E402
from sslp_wirte.benders import Zustand  # noqa: E402

from smrcsp.daten import Instanz, erzeugen  # noqa: E402

NAME = re.compile(r"^smrcsp_(\d+)_(\d+)_(\d+)_(\d+)_k(\d+)_s(\d+)$")
SEED = 0      # Gurobi-Seed für Zustände, die der Kern über `Zustand.aufbauen` baut (NLrb)


@dataclass(frozen=True)
class InstanzSMR:
    """Schnittstelle des Kerns (name, m, S, c, p) über einer `smrcsp.daten.Instanz`."""
    name: str
    roh: Instanz
    m: int
    S: int
    c: np.ndarray
    p: np.ndarray
    nx: int
    xidx: list = field(repr=False)
    zidx: list = field(repr=False)
    koppel: dict = field(repr=False)      # (t, k) → {Index in x: r_jk}, Reihenfolge wie `cl_klasse`

    orakel_alpha = 1.0      # Normierung des Orakels wie RLS* (α = 1,0); 10·‖c‖₁ entartet hier (siehe Modulkopf)

    @classmethod
    def aus(cls, I: Instanz) -> "InstanzSMR":
        xidx, zidx = I.x_index(), I.z_index()
        xpos = {jt: i for i, jt in enumerate(xidx)}
        koppel = {}
        for t in range(I.T0 + 1, I.T + I.T0 + 1):
            for k in range(I.K):
                d: dict[int, float] = {}
                for j in range(I.nJ):
                    for tau in I.S(j, t):
                        d[xpos[(j, tau)]] = d.get(xpos[(j, tau)], 0.0) + float(I.r[j][k])
                koppel[t, k] = d
        c = np.array([I.kosten_x(j, t) for (j, t) in xidx] + [float(I.b[k]) for (t, k) in zidx])
        return cls(name=I.name, roh=I, m=len(xidx) + len(zidx), S=I.N, c=c, p=np.full(I.N, 1.0 / I.N),
                   nx=len(xidx), xidx=xidx, zidx=zidx, koppel=koppel)

    @classmethod
    def laden(cls, name: str) -> "InstanzSMR":
        g = NAME.match(name)
        if not g:
            raise ValueError(f"kein SMRCSP-Name: {name}")
        nJ, nB, T, N, K, saat = map(int, g.groups())
        I = erzeugen(nJ, nB, T, N, saat=saat, K=K)
        assert I.name == name, (I.name, name)
        return cls.aus(I)

    def szenario_untergrenze(self, s: int) -> float:
        return self.roh.rekurs_untergrenze(s)

    @cached_property
    def struktur(self) -> dict:
        """Für Merkmale: Kapazitätszeilen der zweiten Stufe (t, k) in Zeilenfolge, Koeffizienten C (m × Zeilen)."""
        I = self.roh
        zeilen = list(self.koppel)
        C = np.zeros((self.m, len(zeilen)))
        for r, tk in enumerate(zeilen):
            for i, cf in self.koppel[tk].items():
                C[i, r] = cf
        return dict(zeilen=zeilen, C=C, R=np.array([float(I.R[k]) for (_, k) in zeilen]),
                    b=np.array([float(I.b[k]) for (_, k) in zeilen]))

    # ---- Haken des Problem-Adapters (`sslp_wirte.problem`)
    def zustand_bauen(self, _cls=None, threads: int = 1, f32: bool = False) -> Zustand:
        if f32:
            raise ValueError("SMRCSP rechnet in float64")
        return zustand(self, threads, SEED)

    def szenario(self, s: int, env: gp.Env, f32: bool = False) -> "Szenario":
        return Szenario(self, s, env)

    def master_bauen(self, env: gp.Env) -> "Master":
        return Master(self, env)

    @property
    def merkmale_modul(self):
        from smrcsp import merkmale
        return merkmale


# ---------------------------------------------------------------------------------------------------------------------
def _erste_stufe(md: gp.Model, xv: list, ic: InstanzSMR) -> None:
    """Zuordnung je bekanntem Job und Kapazität in 1..T0 (wie `SMRCSPinst._erste_stufe`)."""
    I = ic.roh
    xpos = {jt: i for i, jt in enumerate(ic.xidx)}
    zpos = {tk: ic.nx + i for i, tk in enumerate(ic.zidx)}
    for j in range(I.nJ):
        md.addConstr(quicksum(xv[xpos[(j, t)]] for t in I.fenster(j)) == 1)
    for t in range(1, I.T0 + 1):
        for k in range(I.K):
            md.addConstr(quicksum(float(I.r[j][k]) * xv[xpos[(j, tau)]] for j in range(I.nJ) for tau in I.S(j, t))
                         - I.M * xv[zpos[(t, k)]] <= float(I.R[k]))


def _rekurs(md: gp.Model, ic: InstanzSMR, s: int, vtype: str, xv: list | None):
    """Variablen y, u und Zeilen der zweiten Stufe (wie `SMRCSPinst._rekurs`); gibt (Variablen, Kapazitätszeilen)."""
    I = ic.roh
    yidx, uidx = I.y_index(), I.u_index()
    kosten = [I.kosten_y(b, t) for (b, t) in yidx] + [float(I.b[k]) for (t, k) in uidx]
    ub = {} if vtype == GRB.BINARY else dict(ub=1.0)
    y = [md.addVar(vtype=vtype, obj=kosten[i], **ub) for i in range(len(yidx))]
    u = [md.addVar(vtype=vtype, obj=kosten[len(yidx) + i], **ub) for i in range(len(uidx))]
    ypos = {bt: i for i, bt in enumerate(yidx)}
    upos = {tk: i for i, tk in enumerate(uidx)}
    for b in range(I.nB):
        md.addConstr(quicksum(y[ypos[(b, t)]] for t in I.fensterB(b)) == float(I.a[s][b]))
    kap = []
    for t in range(I.T0 + 1, I.T + I.T0 + 1):
        for k in range(I.K):
            last = quicksum(float(I.rB[b][k]) * y[ypos[(b, tau)]] for b in range(I.nB) for tau in I.SB(b, t))
            if xv is None:
                kap.append(md.addConstr(last - I.M * u[upos[(t, k)]] <= float(I.R[k])))
            else:
                kap.append(md.addConstr(last - I.M * u[upos[(t, k)]]
                                        + quicksum(cf * xv[i] for i, cf in ic.koppel[t, k].items()) <= float(I.R[k])))
    return y + u, kosten, kap


class Szenario:
    """Lagrange-Unterproblem, Rekurs-MILP und Rekurs-LP eines Szenarios; Modelle bleiben bestehen."""

    def __init__(self, ic: InstanzSMR, s: int, env: gp.Env):
        self.inst, self.s = ic, s
        md = gp.Model(env=env)
        md.ModelSense = GRB.MINIMIZE
        self.lx = [md.addVar(vtype=GRB.BINARY, obj=float(ic.c[i])) for i in range(ic.m)]
        _erste_stufe(md, self.lx, ic)
        self.lr, self.kosten, _ = _rekurs(md, ic, s, GRB.BINARY, self.lx)
        md.update()
        self.lagr = md
        self.rc = gp.Model(env=env)
        self.rc.ModelSense = GRB.MINIMIZE
        _, _, self.rc_kap = _rekurs(self.rc, ic, s, GRB.BINARY, None)
        self.rc.update()
        self.lp = gp.Model(env=env)
        self.lp.ModelSense = GRB.MINIMIZE
        self.lp_var, _, self.lp_kap = _rekurs(self.lp, ic, s, GRB.CONTINUOUS, None)
        self.lp.update()
        self.R = [float(ic.roh.R[k]) for (t, k) in ic.koppel]

    def _yobj(self, werte) -> float:
        return float(sum(self.kosten[i] * v for i, v in enumerate(werte)))

    def lagrange(self, pi: np.ndarray, pi0: float, zeitlimit: float) -> kern.Unterergebnis:
        md, m = self.lagr, self.inst.m
        md.Params.TimeLimit = max(zeitlimit, 0.0)
        md.setAttr("Obj", self.lx, [float(v) for v in pi])
        md.setAttr("Obj", self.lr, [pi0 * v for v in self.kosten])
        md.optimize()
        if md.SolCount == 0:
            raise RuntimeError(f"Lagrange-Unterproblem s={self.s}: keine Lösung (Status {md.Status})")
        x = np.asarray(md.getAttr("X", self.lx), dtype=float)
        erg = kern.Unterergebnis(wert=md.ObjVal, schranke=md.ObjBound, x=x, yobj=self._yobj(md.getAttr("X", self.lr)),
                                 status=md.Status, zeit=md.Runtime)
        alle = md.getVars()
        for k in range(1, md.SolCount):
            md.Params.SolutionNumber = k
            xn = md.getAttr("Xn", alle)
            erg.pool.append((np.asarray(xn[:m], dtype=float), self._yobj(xn[m:])))
        if pi0 < 1e-4:                 # wie C&L: yobj bei kaum gewichtetem Rekurs exakt nachrechnen
            erg.yobj = self.rekurs_exakt(x)
            erg.wert = sum(float(pi[j]) * float(x[j]) for j in range(m)) + pi0 * erg.yobj
        return erg

    def _rhs(self, kap: list, x: np.ndarray) -> None:
        for r, (tk, zeile) in enumerate(zip(self.inst.koppel, kap)):
            zeile.RHS = self.R[r] - sum(cf * float(x[i]) for i, cf in self.inst.koppel[tk].items())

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
        g = [0.0] * self.inst.m
        for tk, zeile in zip(self.inst.koppel, self.lp_kap):
            pi = zeile.Pi
            for i, cf in self.inst.koppel[tk].items():
                g[i] -= cf * pi          # rechte Seite R − Σ c x  ⇒  dQ/dx_i = −c·π
        wert = self.lp.ObjVal
        return wert, wert - sum(g[j] * float(x[j]) for j in range(self.inst.m)), np.asarray(g, dtype=float)


class Master(kern.Master):
    """Master des Kerns mit den Nebenbedingungen der ersten Stufe."""

    def __init__(self, ic: InstanzSMR, env: gp.Env):
        super().__init__(ic, env)
        _erste_stufe(self.md, self.x, ic)
        self.md.update()


def zustand(ic: InstanzSMR, threads: int = 1, seed: int = 0) -> Zustand:
    """Wie `Zustand.aufbauen`, mit den SMRCSP-Modellen; `seed` = Gurobi-Seed aller Modelle."""
    t0 = time.time()
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.setParam("Threads", threads)
    if seed:
        env.setParam("Seed", seed)
    env.start()
    z = Zustand(inst=ic, env=env, master=Master(ic, env), szen=[Szenario(ic, s, env) for s in range(ic.S)],
                steigungen=[[] for _ in range(ic.S)])
    z._startrunde()
    z.aufbauzeit = time.time() - t0
    return z


# ---------------------------------------------------------------------------------------------------------------------
def branch_and_cut(z: Zustand, zeitlimit: float, ziel: float = 1e-4, tol: float = 1e-6, log: str = "",
                   speicher_gb: float = 8.0) -> dict:
    """B&C auf dem Master mit allen Wurzel-Cuts wie `SMRCSPinst.BendersBnC`: je Kandidatenlösung (MIPSOL) und
    Szenario Integer-L-Shaped-Cut über x (Untergrenze aus der Instanz) und Benders-Cut. Gurobi wie C&L (Heuristics 0,
    LazyConstraints 1), MIPGap = ziel (0,01 % wie Deng & Xie und Gurobi-Standard)."""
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
    st = dict(mipsol=0, cuts=0, t_rc=0.0, t_lp=0.0, ub_exakt=float("inf"), x_ub=None)
    lb_s = [ic.szenario_untergrenze(s) for s in range(ic.S)]
    c, p = ic.c, ic.p

    def cb(model, where):
        if where != GRB.Callback.MIPSOL:
            return
        if time.time() - t0 >= zeitlimit:
            model.terminate()
            return
        st["mipsol"] += 1
        x = np.array([1.0 if v > 0.5 else 0.0 for v in model.cbGetSolution(ms.x)])
        th = model.cbGetSolution(ms.theta)
        J1 = [i for i in range(ic.nx) if x[i] > 0.5]
        J0 = [i for i in range(ic.nx) if x[i] <= 0.5]
        ub = float(c @ x)
        for s, sz in enumerate(z.szen):
            tl = time.time()
            q = sz.rekurs_exakt(x)
            st["t_rc"] += time.time() - tl
            ub += float(p[s]) * q
            if th[s] < q - tol * (abs(th[s]) + 1):
                model.cbLazy(ms.theta[s] >= q - (q - lb_s[s]) * (quicksum(1 - ms.x[j] for j in J1)
                                                                 + quicksum(ms.x[j] for j in J0)))
                st["cuts"] += 1
            tl = time.time()
            wert, const, g = sz.benders(x)
            st["t_lp"] += time.time() - tl
            if th[s] < wert - tol * (abs(th[s]) + 1):
                model.cbLazy(ms.theta[s] >= const + quicksum(float(g[i]) * ms.x[i] for i in range(ic.m)))
                st["cuts"] += 1
        if ub < st["ub_exakt"]:
            st["ub_exakt"], st["x_ub"] = ub, x.tolist()

    md.optimize(cb)
    loesung = md.SolCount > 0
    return dict(status=int(md.Status), optimal=md.Status == GRB.OPTIMAL, wert=md.ObjVal if loesung else None,
                schranke=md.ObjBound, knoten=int(md.NodeCount), zeit=time.time() - t0, mipsol=st["mipsol"],
                cuts=st["cuts"], t_rc=st["t_rc"], t_lp=st["t_lp"], ub_exakt=st["ub_exakt"], x_ub=st["x_ub"],
                luecke=(md.ObjVal - md.ObjBound) / max(abs(md.ObjVal), 1e-10) if loesung else None)


def cuts_speichern(z: Zustand, datei: Path) -> None:
    """Protokoll aller Masterzeilen a·θ_s + bᵀx >= rhs (Art 0 Benders, 1 Lagrange) für spätere Auswertungen."""
    cuts = z.master.cuts
    np.savez_compressed(datei, s=np.array([k[0] for k in cuts], dtype=np.int32),
                        art=np.array([k[1] for k in cuts], dtype=np.int8), a=np.array([k[2] for k in cuts]),
                        b=np.array([k[3] for k in cuts]).reshape(len(cuts), -1), rhs=np.array([k[4] for k in cuts]))


def rls(ic: InstanzSMR, zeit: float, ziel: float = 1e-4, threads: int = 1, ordner: Path | None = None,
        seed: int = 0, K: int = 10, delta: float = 0.5) -> dict:
    """RLS* (S2: `lbc` = RstrMIP, K = 10, δ = 0,5, α = 1, Frühabbruch), dann B&C mit dem Rest der Zeit."""
    from sslp_wirte.cl import KonfigCL, rstr_lag
    t0 = time.time()
    z = zustand(ic, threads, seed)
    k = KonfigCL(K=K, delta=delta, zeitlimit=zeit, mip=True, newn=True, early=True, threads=threads)
    w = rstr_lag(ic, k, ausgabe=None if ordner is None else ordner / "wurzel", zustand=z)
    return _abschluss(ic, z, w, "RLS", k.name(), t0, zeit, ziel, seed, ordner)


def nlrb(ic: InstanzSMR, zeit: float, ziel: float = 1e-4, ordner: Path | None = None, seed: int = 0,
         modell: dict | None = None, null_ersatzskala: bool = False) -> dict:
    """NLrb (Bauform C, `reihung/wirt.py`) bis zur Paper-Regel, dann B&C mit dem Rest der Zeit (Wandzeit).
    modell = {"netz_art", "modell"} → Netz-Vorschlag auf der Wirtsuhr; None → Orakel-Vorschlag (λ*, σ = 0, Uhr ohne
    Orakel; nur Rauchtest und Speicherprobe, kein Verfahren).
    `null_ersatzskala`: Weiche der zentrierten Suche bei λ' = 0 (Rückfall-Variante `ersatz`, Standard aus)."""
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
        v = OrakelR(ic.name, pool=1, budget=120.0)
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
        w = reihung_lag(ic, k, v, ausgabe=None if ordner is None else ordner / "wurzel",
                        null_ersatzskala=null_ersatzskala)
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
