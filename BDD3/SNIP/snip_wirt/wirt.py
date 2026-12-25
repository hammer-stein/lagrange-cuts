"""SNIP als Wirt im Nachbau-Kern `sslp_wirte` (RLS = `sslp_wirte.cl.rstr_lag`, NLrb = `reihung.wirt.reihung_lag`).

Notation nach Chen & Luedtke (2022): erste Stufe x ∈ {0,1}^|D| (Sensor auf Kante a ∈ D), Budget Σ_a x_a <= b, keine
Kosten in der Zielfunktion (c = 0). Szenario s mit Start u^s, Ziel v^s, Wahrscheinlichkeit p_s:
    Q_s(x) = min π_{u^s}
             s.t. π_i − r_a π_j >= 0                              a = (i, j) ∈ A \\ D
                  π_i − r_a π_j >= −(r_a − q_a) π̄^s_j x_a         a = (i, j) ∈ D
                  π_i − q_a π_j >= 0                              a = (i, j) ∈ D
                  π_{v^s} = 1,  0 <= π <= 1
Der Rekurs ist stetig (ein LP), Q_s ist bei festem x exakt.

Nachbau von `snipMaster.SNIPinst` (Commit f68d740) in der Form des Kerns, damit RLS auf SNIP bitgleich dem Original
folgt (Prüfregel [K4], `k4.py`). Übernommen wie im Original ([K2]):
- Daten wie `readData`: Kanten in Dateireihenfolge (zuerst A \\ D aus `nonint_`, dann D aus `int_`), Knoten
  aufsteigend nach ID, Zahlen als Python-float, p und π̄ als float64; jede zweite Zeile wie `x.index(line) % 2`.
- Ein gemeinsames Rekurs-LP für alle Szenarien (`scenrc`), ohne Zurücksetzen zwischen den Aufrufen: Gurobi startet
  jedes LP aus der Basis des vorigen Aufrufs, gleich welches Szenario. Die Reihenfolge der Aufrufe bestimmt also die
  Duale bei Entartung; der Wirt ruft das LP in derselben Folge wie das Original.
- Benders-Phase mit Schnittebenen (`addBenders(method='cutpl')`, tol 1e-4) statt der Level-Methode von SSLP.
- B&C wie `BendersBnC`: x binär, Lazy-Callback mit Benders-Cuts an jeder neuen Lösung (tol 1e-6, x ungerundet),
  Heuristics 0, sonst Gurobi-Standard (MIPGap 1e-4).
Modelle, die nicht zum Wirt gehören (Merkmale des Netzes, Orakel), bekommen ein eigenes Rekurs-LP, damit sie die
Bahn des Wirts nicht verändern.
"""
from __future__ import annotations

import hashlib
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

SNIP = Path(__file__).resolve().parents[1]
SSLP = SNIP.parent / "SSLP"
if str(SSLP) not in sys.path:
    sys.path.insert(0, str(SSLP))

import gurobipy as gp  # noqa: E402
import numpy as np  # noqa: E402
from gurobipy import GRB, quicksum  # noqa: E402

from sslp_wirte import modell as kern  # noqa: E402
from sslp_wirte.benders import Zustand  # noqa: E402

CL_DATEN = SNIP / "daten" / "chen_luedtke" / "Instances_SNIP"     # Kopie von Instances/SNIP aus dem C&L-Repo
FRISCH = SNIP / "daten" / "frisch"                                # erzeugte Instanzen (`generator.py`)
BUDGETS = (30, 50, 70, 90)
FOKUS = [f"instance{i}_{b}" for b in BUDGETS for i in range(5)]  # snipno 3, Reihenfolge wie die C&L-Tabellen


# ---------------------------------------------------------------------------------------------------- Daten
@dataclass(frozen=True, eq=False)
class InstanzSNIP:
    """Schnittstelle des Kerns (name, m, S, c, p) und die Haken von `sslp_wirte.problem`."""
    name: str
    m: int                      # |D| = Nfv
    S: int
    c: np.ndarray               # Zielkoeffizienten der ersten Stufe: 0 (cVec)
    p: np.ndarray               # float64 wie SCEN[:, 2]
    R: float                    # Budget b
    n_knoten: int
    A: tuple                    # Kanten A \ D: (i, j, r, r) mit Knotenindizes, Python-float
    AD: tuple                   # Kanten D: (i, j, r, q)
    start: np.ndarray           # Knotenindex u^s
    ziel: np.ndarray            # Knotenindex v^s
    psi: np.ndarray             # π̄ (S × |N|), float64
    meta: dict = field(default_factory=dict)

    orakel_alpha = 0.1

    def szenario_untergrenze(self, s: int) -> float:
        return 0.0

    # -- Haken des Kerns (sslp_wirte.problem) --------------------------------------------------------------------
    def zustand_bauen(self, cls, threads: int = 1, f32: bool = False) -> "ZustandSNIP":
        return zustand(self, threads=threads)

    def szenario(self, s: int, env: gp.Env, f32: bool = False) -> "Szenario":
        return Szenario(self, s, env)            # eigenes Rekurs-LP: verändert die Bahn des Wirts nicht

    @property
    def merkmale_modul(self):
        from snip_wirt import merkmale
        return merkmale

    def fingerabdruck(self) -> str:
        h = hashlib.sha256()
        for a in (np.array(self.A, float), np.array(self.AD, float), self.start, self.ziel, self.p, self.psi):
            h.update(np.ascontiguousarray(a).tobytes())
        h.update(repr((self.m, self.R, self.n_knoten)).encode())
        return h.hexdigest()


def _datenzeilen(pfad: Path) -> list[str]:
    """Wie `readData`: Textmodus (universelle Zeilenenden; aus \\r\\r\\n werden Datenzeile und Leerzeile), dann nur
    die Zeilen, deren erstes Vorkommen einen geraden Index hat."""
    with open(pfad) as f:
        x = f.readlines()
    return [line for line in x if x.index(line) % 2 == 0]


def laden(name: str, snipno: int = 3, psi: str = "datei", ordner: Path | None = None) -> InstanzSNIP:
    """`instance<k>_<b>` (C&L-Daten, Ordner `CL_DATEN`) oder `<frisch>_<b>` mit `ordner` (Generator).

    psi: "datei" = `psi_reformat.txt` des Ordners (bei den C&L-Daten wie in der Literatur für alle fünf Instanzen,
    passt aber nur zu Instanz 0); "berechnet" = π̄ je Instanz aus den eigenen r (zuverlässigster Weg ohne Sensoren)."""
    assert snipno in (1, 2, 3, 4) and psi in ("datei", "berechnet")
    basis, budget = name.rsplit("_", 1)
    ordner = Path(ordner) if ordner is not None else CL_DATEN
    A, AD, N = [], [], []
    for line in _datenzeilen(ordner / f"nonint_{basis}.txt"):
        z = line.strip("\n").split("\t\t")
        z = [int(z[0]), int(z[1]), float(z[2]), float(z[2])]
        N += [z[0], z[1]]
        A.append(z)
    for line in _datenzeilen(ordner / f"int_{basis}.txt"):
        z = line.strip("\n").split("\t\t")
        q = {1: lambda: float(z[3]), 2: lambda: 0.5 * float(z[2]), 3: lambda: 0.1 * float(z[2]), 4: lambda: 0.0}
        z = [int(z[0]), int(z[1]), float(z[2]), q[snipno]()]
        N += [z[0], z[1]]
        AD.append(z)
    knoten = np.sort(np.unique(np.array(N)))
    ind = {int(k): i for i, k in enumerate(knoten)}
    with open(ordner / "Scenarios.txt") as f:
        scen = np.array([[int(z[0]), int(z[1]), float(z[2])] for z in
                         (line.strip("\n").split("\t") for line in f.readlines())])
    if psi == "datei":
        with open(ordner / "psi_reformat.txt") as f:
            PSI = np.array([[float(v) for v in line.strip("\n").split(" ")] for line in f.readlines()])
    else:
        PSI = psi_berechnen(A + AD, knoten, ind, scen)
    kanten = lambda L: tuple((ind[a[0]], ind[a[1]], a[2], a[3]) for a in L)   # noqa: E731
    S = len(scen)
    assert PSI.shape == (S, len(knoten)), PSI.shape
    inst = InstanzSNIP(name=f"{name}_{snipno}" + ("" if psi == "datei" else "_psiber"), m=len(AD), S=S,
                       c=np.zeros(len(AD)), p=scen[:, 2].astype(float), R=float(budget), n_knoten=len(knoten),
                       A=kanten(A), AD=kanten(AD),
                       start=np.array([ind[int(v)] for v in scen[:, 0]]), ziel=np.array([ind[int(v)] for v in scen[:, 1]]),
                       psi=PSI, meta=dict(ordner=str(ordner), snipno=snipno, psi=psi, budget=int(budget), basis=basis))
    return inst


def zuverlaessigkeit(kanten, n: int, ziel: int) -> np.ndarray:
    """Max-Produkt-Dijkstra: höchste Wahrscheinlichkeit, von jedem Knoten unentdeckt nach `ziel` zu kommen (r ohne
    Sensoren auf allen Kanten). Unerreichbar: 0."""
    import heapq
    ein: dict[int, list] = {}
    for i, j, r in kanten:
        ein.setdefault(j, []).append((i, r))
    best = np.zeros(n)
    best[ziel] = 1.0
    fertig = np.zeros(n, bool)
    heap = [(-1.0, ziel)]
    while heap:
        w, j = heapq.heappop(heap)
        if fertig[j]:
            continue
        fertig[j] = True
        for i, r in ein.get(j, []):
            k = -w * r
            if k > best[i]:
                best[i] = k
                heapq.heappush(heap, (-k, i))
    return best


def psi_berechnen(kanten_roh, knoten, ind, scen) -> np.ndarray:
    kanten = [(ind[a[0]], ind[a[1]], a[2]) for a in kanten_roh]
    je_ziel = {}
    for t in sorted(set(int(v) for v in scen[:, 1])):
        je_ziel[t] = zuverlaessigkeit(kanten, len(knoten), ind[t])
    return np.vstack([je_ziel[int(t)] for t in scen[:, 1]])


# ---------------------------------------------------------------------------------------------------- Modelle
class RekursLP:
    """`scenrc` von C&L: ein LP für alle Szenarien; Zeilen A \\ D, dann je a ∈ D die Kopplungszeile (subgCon) und die
    Zeile mit q. Je Aufruf: rechte Seiten der Kopplung für x und s, π_{v^s} >= 1, Ziel π_{u^s}; danach zurück."""

    def __init__(self, inst: InstanzSNIP, env: gp.Env):
        md = gp.Model(env=env)
        md.modelSense = GRB.MINIMIZE
        y = {i: md.addVar(lb=0.0, ub=1.0, obj=0.0, name="y" + str(i)) for i in range(inst.n_knoten)}
        for a in inst.A:
            md.addConstr(y[a[0]] - a[2] * y[a[1]] >= 0)
        self.sub = {}
        for i, a in enumerate(inst.AD):
            self.sub[i] = md.addConstr(y[a[0]] - a[2] * y[a[1]] >= 0, name="subgCon" + str(i))
            md.addConstr(y[a[0]] - a[3] * y[a[1]] >= 0)
        md.update()
        self.md, self.y, self.inst = md, y, inst
        self.aufrufe = 0

    def loesen(self, s: int, x, werte: bool = False) -> tuple[float, float, np.ndarray]:
        """Wie `SolveBendersSub`: (Q_s(x), const, g) mit Q_s(x') >= const + gᵀx'. werte=True (nur Merkmale): y und die
        Schlupfe der Kopplungszeilen vor dem Zurücksetzen in `self.werte` ablegen (danach verwirft Gurobi die Lösung)."""
        inst, md, sub = self.inst, self.md, self.sub
        AD, psi = inst.AD, inst.psi
        for i in range(inst.m):
            sub[i].RHS = -(AD[i][2] - AD[i][3]) * psi[s, AD[i][1]] * x[i]
        self.y[int(inst.ziel[s])].lb = 1.0
        self.y[int(inst.start[s])].obj = 1.0
        md.update()
        md.optimize()
        if md.Status != GRB.OPTIMAL:
            raise RuntimeError(f"Rekurs-LP s={s}: Status {md.Status}")
        wert = md.objval
        subg = [-(AD[i][2] - AD[i][3]) * psi[s, AD[i][1]] * sub[i].pi for i in range(inst.m)]
        const = md.objval - sum(subg[i] * x[i] for i in range(inst.m))
        if werte:
            self.werte = (np.asarray(md.getAttr("X", [self.y[i] for i in range(inst.n_knoten)]), dtype=float),
                          np.asarray(md.getAttr("Slack", [sub[i] for i in range(inst.m)]), dtype=float))
        self.y[int(inst.ziel[s])].lb = 0.0
        self.y[int(inst.start[s])].obj = 0.0
        md.update()
        self.aufrufe += 1
        return wert, const, np.array([float(v) for v in subg])


class Szenario:
    """Lagrange-Unterproblem (`scensub[s]`) und Rekurs; das Rekurs-LP ist im Wirt das gemeinsame `RekursLP`."""

    def __init__(self, inst: InstanzSNIP, s: int, env: gp.Env, lp: RekursLP | None = None):
        self.inst, self.s = inst, s
        self.rlp = lp if lp is not None else RekursLP(inst, env)
        self.rc = self.rlp.md
        md = gp.Model(env=env)
        md.setParam("OutputFlag", False)
        md.modelSense = GRB.MINIMIZE
        x = {i: md.addVar(vtype=GRB.BINARY, obj=float(inst.c[i]), name="x" + str(i)) for i in range(inst.m)}
        y = {i: md.addVar(lb=0.0, ub=1.0, obj=0.0, name="y" + str(i)) for i in range(inst.n_knoten)}
        y[int(inst.start[s])].obj = 1.0
        md.addConstr(quicksum(x[i] for i in range(inst.m)) <= inst.R)
        for a in inst.A:
            md.addConstr(y[a[0]] - a[2] * y[a[1]] >= 0)
        for i, a in enumerate(inst.AD):
            md.addConstr(y[a[0]] - a[2] * y[a[1]] >= -(a[2] - a[3]) * inst.psi[s, a[1]] * x[i])
            md.addConstr(y[a[0]] - a[3] * y[a[1]] >= 0)
        md.addConstr(y[int(inst.ziel[s])] == 1)
        md.update()
        self.lagr, self.lx, self.ly = md, [x[i] for i in range(inst.m)], y
        self.ystart = y[int(inst.start[s])]
        self.i_start = inst.m + int(inst.start[s])

    def lagrange(self, pi: np.ndarray, pi0: float, zeitlimit: float) -> kern.Unterergebnis:
        """Wie `SolveScenSub`: min πᵀx + π0·π_{u^s} über die Kopie {x binär, Σx <= b, π zulässig}."""
        md, m = self.lagr, self.inst.m
        md.Params.TimeLimit = max(zeitlimit, 0.0)
        for i in range(m):
            self.lx[i].obj = float(pi[i])
        self.ystart.obj = float(pi0)
        md.update()
        md.optimize()
        if md.SolCount == 0:
            raise RuntimeError(f"Lagrange-Unterproblem s={self.s}: keine Lösung (Status {md.Status})")
        x = np.asarray([v.x for v in self.lx], dtype=float)
        erg = kern.Unterergebnis(wert=md.objval, schranke=md.ObjBound, x=x, yobj=self.ystart.x, status=md.Status,
                                 zeit=md.Runtime)
        for k in range(md.SolCount - 1):
            md.setParam("SolutionNumber", k + 1)
            xn = md.Xn
            erg.pool.append((np.asarray(xn[:m], dtype=float), xn[self.i_start]))
        if pi0 < 1e-4:                 # wie C&L: Rekurs bei kaum gewichtetem π0 exakt nachrechnen
            erg.yobj = self.benders(x)[0]
            erg.wert = sum(float(pi[j]) * float(x[j]) for j in range(m)) + pi0 * erg.yobj
        return erg

    def benders(self, x: np.ndarray) -> tuple[float, float, np.ndarray]:
        return self.rlp.loesen(self.s, [float(v) for v in x])

    def rekurs_exakt(self, x: np.ndarray, zeitlimit: float = float("inf")) -> float:
        """Q_s(x): der Rekurs ist stetig, das LP ist exakt."""
        return self.benders(x)[0]


class Master(kern.Master):
    """Master des Kerns (θ vor x, Ziel pᵀθ + cᵀx) mit der Budgetzeile Σx <= b wie `BuildPrimal`."""

    def __init__(self, inst: InstanzSNIP, env: gp.Env):
        super().__init__(inst, env)
        self.budget = self.md.addConstr(quicksum(self.x[i] for i in range(inst.m)) <= inst.R)
        self.md.update()


class ZustandSNIP(Zustand):
    """Zustand des Kerns; die Benders-Phase ist für SNIP die Schnittebenen-Methode des Originals."""

    def benders_level(self, tol: float = 1e-4, zeitlimit: float = 3600.0) -> dict:
        """Name wie im Kern (die Wirte rufen `benders_level`); gerechnet wird `addBenders(method='cutpl')`:
        Master-LP → Benders-Cuts aller verletzten Szenarien am LP-Punkt → Master-LP, bis kein Cut mehr verletzt ist."""
        t0 = time.time()
        inst, ms = self.inst, self.master
        _, x, theta = ms.loesen()
        ub, lb, it, weiter, neu = float("inf"), -float("inf"), 0, True, 0
        if not hasattr(self, "benders_protokoll"):
            self.benders_protokoll = []          # je Iteration (LB, Cuts gesamt) wie `addBenders(store=True)`
        while weiter and time.time() - t0 < zeitlimit:
            it += 1
            weiter = False
            wert_x = sum(inst.c[i] * x[i] for i in range(inst.m))
            for s, sz in enumerate(self.szen):
                wert, const, g = sz.benders(x)
                if theta[s] < wert - tol * (abs(theta[s]) + 1):
                    ms.benders_cut(s, const, g)
                    self.steigungen[s].append(g)
                    self.n_cuts += 1
                    neu += 1
                    weiter = True
                wert_x = wert_x + inst.p[s] * wert
            lb, x_neu, theta = ms.loesen()
            ub = min(ub, wert_x)
            self.benders_protokoll.append((float(lb), self.n_cuts))
            if weiter:
                x = x_neu
        if not hasattr(self, "lp_cuts"):
            self.lp_cuts = len(ms.cuts)
        return {"iterationen": it, "zeit": time.time() - t0, "lb": lb, "ub": float(ub), "neue_cuts": neu}


def umgebung(threads: int = 1, seed: int | None = None) -> gp.Env:
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.setParam("Threads", threads)
    if seed is not None:
        env.setParam("Seed", seed)
    env.start()
    return env


def zustand(inst: InstanzSNIP, threads: int = 1, seed: int | None = None) -> ZustandSNIP:
    """Wie `readData` + `BuildPrimal`: Szenariomodelle, gemeinsames Rekurs-LP, Master, Startrunde (`addBenders(init)`).
    seed None = Gurobi-Standard (wie das Original)."""
    t0 = time.time()
    env = umgebung(threads, seed)
    lp = RekursLP(inst, env)          # getrennte Modelle: die Bauordnung ändert keinen Lösungspfad
    szen = [Szenario(inst, s, env, lp=lp) for s in range(inst.S)]
    z = ZustandSNIP(inst=inst, env=env, master=Master(inst, env), szen=szen, steigungen=[[] for _ in range(inst.S)])
    z.rlp = lp
    z._startrunde()
    z.aufbauzeit = time.time() - t0
    return z


# ---------------------------------------------------------------------------------------------------- B&C und RLS
def branch_and_cut(z: ZustandSNIP, zeitlimit: float, ziel: float | None = None, tol: float = 1e-6, log: str = "",
                   speicher_gb: float | None = None) -> dict:
    """Wie `BendersBnC`: x binär, Lazy-Callback mit Benders-Cuts an jeder neuen Lösung (MIPSOL), Heuristics 0.
    ziel None = Gurobi-Standard (MIPGap 1e-4, wie C&L); sonst MIPGap = ziel."""
    inst, ms = z.inst, z.master
    md = ms.md
    t0 = time.time()
    for v in ms.x:
        v.vtype = GRB.BINARY
    if log:
        md.Params.LogFile = log
        md.Params.OutputFlag = 1
        md.Params.LogToConsole = 0
    md.update()
    st = dict(mipsol=0, cuts=0, t_lp=0.0)

    def cb(model, where):
        if where != GRB.Callback.MIPSOL:
            return
        st["mipsol"] += 1
        x = [model.cbGetSolution(v) for v in ms.x]
        th = [model.cbGetSolution(v) for v in ms.theta]
        for s, sz in enumerate(z.szen):
            tl = time.time()
            wert, const, g = sz.rlp.loesen(s, x)
            st["t_lp"] += time.time() - tl
            if th[s] < wert - tol * (abs(th[s]) + 1):
                model.cbLazy(ms.theta[s] >= const + quicksum(float(g[i]) * ms.x[i] for i in range(inst.m)))
                st["cuts"] += 1

    md.Params.Heuristics = 0.0
    md.update()
    md.Params.lazyConstraints = 1
    md.Params.timeLimit = max(zeitlimit, 1.0)
    if ziel is not None:
        md.Params.MIPGap = ziel
    if speicher_gb is not None:
        md.Params.SoftMemLimit = speicher_gb
    md.optimize(cb)
    loesung = md.SolCount > 0
    return dict(status=int(md.Status), optimal=md.Status == GRB.OPTIMAL, wert=md.ObjVal if loesung else None,
                schranke=md.ObjBound, knoten=int(md.NodeCount), zeit=time.time() - t0, mipsol=st["mipsol"],
                cuts=st["cuts"], t_lp=st["t_lp"],
                x=[float(v.X) for v in ms.x] if loesung else None,
                luecke=(md.ObjVal - md.ObjBound) / max(abs(md.ObjVal), 1e-10) if loesung else None)


def cuts_speichern(z: Zustand, datei: Path) -> None:
    """Protokoll aller Masterzeilen a·θ_s + bᵀx >= rhs (Art 0 Benders, 1 Lagrange)."""
    cuts = z.master.cuts
    np.savez_compressed(datei, s=np.array([k[0] for k in cuts], dtype=np.int32),
                        art=np.array([k[1] for k in cuts], dtype=np.int8), a=np.array([k[2] for k in cuts]),
                        b=np.array([k[3] for k in cuts]).reshape(len(cuts), -1), rhs=np.array([k[4] for k in cuts]))


def konfig_rls(K: int = 10, zeit: float = 7200.0, early: bool = True, threads: int = 1):
    """RLS-Einstellung von C&L für SNIP: RstrMIP, δ = 0,5, α (pi0Coef) = 0,1, tol 1e-6; LBC = K 10 + earlyTmn."""
    from sslp_wirte.cl import KonfigCL
    return KonfigCL(K=K, delta=0.5, alpha=0.1, tol=1e-6, benders_tol=1e-4, zeitlimit=zeit, mip=True, newn=True,
                    early=early, threads=threads)


def rls(inst: InstanzSNIP, zeit: float = 7200.0, K: int = 10, early: bool = True, bnc: bool = True,
        threads: int = 1, seed: int | None = None, ordner: Path | None = None, ziel: float | None = None) -> dict:
    """LBC wie `RunSnip(method=4, ifBnC=True, earlyTmn=True)`: Aufbau außerhalb der Uhr, Wurzel mit `zeit` als
    Limit, B&C mit dem Rest (tTotalLimit − tCut)."""
    from sslp_wirte.cl import rstr_lag
    z = zustand(inst, threads, seed)
    k = konfig_rls(K, zeit, early, threads)
    t0 = time.time()
    w = rstr_lag(inst, k, ausgabe=None if ordner is None else ordner / "wurzel", zustand=z)
    t_cut = time.time() - t0
    if ordner is not None:
        cuts_speichern(z, ordner / "cuts.npz")
    b = None
    if bnc:
        b = branch_and_cut(z, zeit - t_cut, ziel=ziel, log="" if ordner is None else str(ordner / "bnc.log"))
    return dict(instanz=inst.name, verfahren="RLS", konfig=k.name(), seed=seed, lp_schranke=w["lp_schranke"],
                wurzel_lb=w["lb"], wurzel_zeit=t_cut, aufbauzeit=z.aufbauzeit, runden=w["runden"],
                abbruch=w["abbruch"], verlauf=w["verlauf"], schranken=w["schranken"], bnc=b,
                gesamtzeit=t_cut + (b["zeit"] if b else 0.0), n_cuts=len(z.master.cuts), lp_aufrufe=z.rlp.aufrufe)
