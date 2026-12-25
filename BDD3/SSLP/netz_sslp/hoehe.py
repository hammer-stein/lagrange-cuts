"""Nachtlauf Blöcke M und T (15.12.2026, `netz_sslp/NACHTLAUF_PLAN.md`): Höhe von Lagrange-Cuts an mehreren Punkten,
exakt per MILP, und Mastergewinn. Gurobi-Seite (.venv-g10); das Training in torch liegt in `hoehe_torch.py`.

Notation (concept.md §2): Szenario s, Anker x̂ mit Masterschätzung θ̂ = θ̂_s(x̂), Vorschlag λ (Netz-Vorzeichen,
λ = −π bei π0 = 1). Das Szenario-MILP L_s(λ) = min_z Q_s(z) − λᵀz hängt nicht vom Punkt ab; eine Lösung liefert die
Höhe an jedem Punkt q:  h(λ, q) = L_s(λ) + λᵀq − θ̂_s(q). Gültig ist der Cut mit der dualen Schranke von L_s.

Punkte je Zustand (Block T0, `punkte`):
- 0: der Anker x̂ mit θ̂ aus dem Zustand;
- 1: y*, die B&C-Lösung der Instanz (`analyse_funktion/ystern`), θ̂_s(y*) aus den Masterzeilen von s zum Aufruf;
- 2: ŷ_next, der nächste Anker desselben Szenarios auf der gespeicherten Bahn, θ̂ ebenso zum Aufruf.
Größte mögliche Höhe an q: Q̆_s(q) − θ̂_s(q) mit der konvexen Hülle Q̆_s. An binären Punkten ist Q̆_s = Q_s (MILP).
Die Anker sind fast immer fraktional (LP-Master, gemessen 96–100 %): am Anker dient die Orakelhöhe h* des Zustands
als Nenner, an ŷ_next gilt Q̆_s(ŷ_next) ≈ θ̂_j + h*_j aus dem nächsten Zustand j (Orakelhöhe, leicht unter dem
Maximum, siehe Funktionsanalyse L1). Ein Punkt gilt nur, wenn sein Nenner
> 1e-4 · max(1, |Q|) ist (sonst ist dort nichts zu gewinnen; späte Zustände kleiner Instanzen sind oft so) und, für
ŷ_next, wenn er existiert.
Entartete Anker (25.12.2026, Nutzerentscheid nach dem FMCND-Rauchtest): Liegt x̂ außerhalb der konvexen Hülle der
zulässigen ganzzahligen Punkte von s (unvollständiger Rekurs), ist das Lagrange-Dual unbeschränkt; das Orakel liefert
dann ‖λ*‖ bis 1e12 und h* bis 1e11. Ein solcher Nenner gibt h̃ ≈ 0 (kein Gradient) bei Höchstgewicht ω = 5 und verdünnt
das Signal. Ein Nenner aus h* (Anker, und ŷ_next über h*_j) gilt daher nur, wenn max|U*| = max|slog(λ*·sk)| ≤ U_DECKEL
ist: Kein Netz kann ein λ jenseits der u-Kappe ausgeben. SSLP bitgleich: die wenigen Zustände über 8 sind schon nach
NENNER_MIN ungültig (h* ≤ 0) oder binär (0 von 22 797 Masken geändert).

Relative Höhe h̃(λ, q) = h(λ, q) / Nenner(q) ≤ 1; soft-min über die gültigen Punkte mit Temperatur τ.
Mastergewinn G (concept.md §2, Validierung und Ziel C): Master zum Aufruf aus den ersten n_master Zeilen
(`nlrb_daten`), G = LB(Master + Cut) − LB(Master); dazu der neue Masterpunkt und der Dualwert des Cuts (Hüllensatz:
dG/dλ = μ · (y_neu − z(λ))).

Treffer (wie die Funktionsanalyse, L3): Höhe am Anker ≥ Niveau(h_hi, ε) − Toleranz mit dem zertifizierten Maximum
h_hi aus `analyse_funktion/boxen_exakt` (nur für die dort geprüften Zustände).
"""
from __future__ import annotations

import os
import time
from functools import lru_cache
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
NETZ = SSLP / "netz_sslp"
DATEN = NETZ / "nlrb_daten/20261210-120044"
YSTERN = NETZ / "analyse_funktion/ystern"
BOXEN = NETZ / "analyse_funktion/boxen_exakt"
MILP_LIMIT = 60.0
NENNER_MIN = 1e-4          # Punkt gültig, wenn die größte mögliche Höhe > 1e-4 · |Q| (sonst nichts zu gewinnen)
U_DECKEL = 8.0             # Obergrenze der u-Kappe (`kette`: min(8, max|U|)); Nenner aus h* nur bei max|U*| ≤ 8
N_PKT = 3
PUNKTE = ("anker", "ystern", "naechster")


def npz(p) -> dict:
    with np.load(p, allow_pickle=False) as d:
        return dict(d)


@lru_cache(maxsize=2)
def zustaende(name: str) -> dict:
    return npz(Path(os.environ.get("NLRB_TRAIN_DATA", DATEN)) / name / "zustaende.npz")


@lru_cache(maxsize=4)
def instanz(name: str):
    from sslp_wirte.problem import laden
    return laden(name)


@lru_cache(maxsize=1)
def umgebung():
    import gurobipy as gp
    from sslp_wirte.modell import umgebung as u
    if gp.gurobi.version()[0] != 10:
        raise RuntimeError(f"SSLP braucht Gurobi 10, gefunden {gp.gurobi.version()}")
    return u(1)


@lru_cache(maxsize=64)
def szenario(name: str, s: int):
    from sslp_wirte.problem import szenario
    from netz_sslp.analyse_funktion_dual import genau
    inst = instanz(name)
    sz = szenario(inst, s, umgebung())
    if hasattr(inst, "roh"):
        sz.lagr.Params.MIPGap = 0
        sz.lagr.Params.MIPGapAbs = 1e-7
        return sz
    return genau(sz)


@lru_cache(maxsize=16)
def ystern(name: str) -> tuple[np.ndarray, dict]:
    d = npz(Path(os.environ.get("NLRB_TRAIN_OPT", YSTERN)) / f"{name}.npz")
    x = np.unique(np.rint(d["x"]), axis=0)
    if len(x) != 1:
        raise RuntimeError(f"{name}: y* nicht eindeutig")
    return x[0], {int(s): float(h) for s, h in zip(d["idx"], d["h"])}


@lru_cache(maxsize=16)
def zertifikate(name: str) -> dict:
    """idx → (h_lo, h_hi) der zertifizierten unnormierten Maxima (nur Stichprobe der Funktionsanalyse)."""
    p = BOXEN / f"{name}.npz"
    if not p.is_file():
        return {}
    d = npz(p)
    return {int(i): (float(a), float(b)) for i, a, b in zip(d["idx"], d["h_lo"], d["h_hi"])}


def binaer(x: np.ndarray) -> bool:
    return bool(np.all(np.abs(x - np.rint(x)) <= 1e-6))


def theta_dach(b: dict, s: int, n_master: int, q: np.ndarray, untergrenze: float) -> float:
    """Masterschätzung θ̂_s(q) aus den ersten n_master Zeilen (a·θ_s + bᵀx ≥ rhs)."""
    cs = np.asarray(b["cut_s"][:n_master], int)
    k = np.flatnonzero((cs == s) & (b["cut_a"][:n_master] > 0))
    w = untergrenze
    if len(k):
        w = max(w, float(np.max((b["cut_rhs"][k] - b["cut_b"][k] @ q) / b["cut_a"][k])))
    return w


def naechster_index(b: dict) -> np.ndarray:
    """Je Zustand i der nächste Zustand desselben Szenarios mit anderem Anker (−1: keiner)."""
    s, x = np.asarray(b["s"], int), np.asarray(b["x"], float)
    aus = np.full(len(s), -1)
    letzter: dict[int, int] = {}
    for i in range(len(s) - 1, -1, -1):
        j = letzter.get(int(s[i]), -1)
        while j >= 0 and np.allclose(x[j], x[i], atol=1e-9):
            j = aus[j]
        aus[i] = j
        letzter[int(s[i])] = i
    return aus


def entartet(b: dict, i: int, m: int) -> bool:
    """λ* des Zustands i jenseits der u-Kappe (unbeschränktes Lagrange-Dual, siehe Modulkopf)."""
    from netz_sslp.ridge_merkmale import skala, slog
    lam = np.asarray(b["lam_stern"][i], float)
    if not np.all(np.isfinite(lam)):
        return False                        # ohne Label: fällt beim Packen ohnehin weg
    return float(np.abs(slog(lam * skala(m, float(b["theta"][i])))).max()) > U_DECKEL


# ---------------------------------------------------------------- T0: Punkte je Zustand
def punkte_job(job: tuple[str, list[int]]) -> dict:
    """Punkte, θ̂, Nenner und Gültigkeit für die Zustände idx einer Instanz."""
    name, idx = job
    inst, b = instanz(name), zustaende(name)
    m = inst.m
    ys, qs_y = ystern(name)
    nach = naechster_index(b)
    P = np.zeros((len(idx), N_PKT, m))
    T, Q, V = np.zeros((len(idx), N_PKT)), np.full((len(idx), N_PKT), np.nan), np.zeros((len(idx), N_PKT), bool)
    rek: dict[tuple, float] = {}

    def q_s(s, y):
        key = (s, tuple(np.rint(y).astype(int)))
        if key not in rek:
            rek[key] = szenario(name, s).rekurs_exakt(np.rint(y), MILP_LIMIT)
        return rek[key]

    for a, i in enumerate(idx):
        s, nm, x, th = int(b["s"][i]), int(b["n_master"][i]), np.asarray(b["x"][i], float), float(b["theta"][i])
        ug = inst.szenario_untergrenze(s)
        P[a, 0], T[a, 0] = x, th
        if binaer(x):
            Q[a, 0] = q_s(s, x)
            den = Q[a, 0] - th
        else:
            Q[a, 0] = np.nan
            den = float(b["h_stern"][i])
        V[a, 0] = den > NENNER_MIN * max(1.0, abs(th)) and (binaer(x) or not entartet(b, i, m))
        P[a, 1], T[a, 1], Q[a, 1] = ys, theta_dach(b, s, nm, ys, ug), qs_y[s]
        V[a, 1] = Q[a, 1] - T[a, 1] > NENNER_MIN * max(1.0, abs(Q[a, 1]))
        j = int(nach[i])
        if j >= 0:
            # ŷ_next ist meist fraktional (LP-Master): Q̆_s(ŷ_next) ≈ θ̂_j + h*_j aus dem nächsten Zustand j
            y = np.asarray(b["x"][j], float)
            P[a, 2], T[a, 2] = y, theta_dach(b, s, nm, y, ug)
            Q[a, 2] = q_s(s, y) if binaer(y) else float(b["theta"][j]) + float(b["h_stern"][j])
            V[a, 2] = Q[a, 2] - T[a, 2] > NENNER_MIN * max(1.0, abs(Q[a, 2])) and (binaer(y) or not entartet(b, j, m))
    D = np.where(np.isnan(Q), np.nan, Q - T)
    D[:, 0] = np.where(np.isnan(Q[:, 0]), b["h_stern"][idx], D[:, 0])
    return dict(name=name, idx=np.asarray(idx), P=P, T=T, Q=Q, D=D, V=V)


# ---------------------------------------------------------------- Cache der MILP-Lösungen (Ersatzmodell)
def cache_start(name: str) -> dict:
    """Alle bekannten (s, z, Q_s(z)) der Instanz aus der gespeicherten Bahn (gilt für jeden Zustand von s)."""
    b = zustaende(name)
    h = np.asarray(b["hist_daten"], float)
    leer = dict(s=np.zeros(0, int), z=np.zeros((0, h.shape[1] - 1), np.int8), q=np.zeros(0))
    return cache_dazu(leer, np.asarray(b["hist_s"], int), h[:, :-1], h[:, -1])     # doppelte (s, z) zusammengefasst


def cache_dazu(cache: dict, s: np.ndarray, z: np.ndarray, q: np.ndarray) -> dict:
    """Neue Zeilen anhängen; je (s, z) zählt der kleinste Wert (Rekurswert aus einer zulässigen Lösung)."""
    S = np.r_[cache["s"], s]
    Z = np.r_[cache["z"], np.rint(z).astype(np.int8)]
    Qv = np.r_[cache["q"], q]
    key = np.c_[S[:, None], Z]
    ordnung = np.lexsort((Qv, *key.T[::-1]))
    key, S, Z, Qv = key[ordnung], S[ordnung], Z[ordnung], Qv[ordnung]
    neu = np.r_[True, np.any(key[1:] != key[:-1], axis=1)]
    return dict(s=S[neu], z=Z[neu], q=Qv[neu])


# ---------------------------------------------------------------- exakte Bewertung
def _master(name: str, n_master: int):
    import gurobipy as gp
    from sslp_wirte.modell import Master
    b, inst = zustaende(name), instanz(name)
    ma = inst.master_bauen(umgebung()) if hasattr(inst, "master_bauen") else Master(inst, umgebung())
    ma.md.Params.OutputFlag = 0
    for j in range(n_master):
        ma.cut_einfuegen(int(b["cut_s"][j]), float(b["cut_a"][j]), b["cut_b"][j], float(b["cut_rhs"][j]))
    ma.md.update()
    lb0, _, _ = ma.loesen()
    return ma, lb0


def bewerte_job(job: tuple) -> dict:
    """job = (name, i, L, mit_master, zeilen_merken): L (k, m) Vorschläge im Netz-Vorzeichen λ.
    Rückgabe je Vorschlag: Höhe (gültig, untere Schranke) an den 3 Punkten, MILP-Lösung (z, Q) samt Pool für den
    Cache, Status; mit Master zusätzlich G, μ, y_neu, θ_neu(y_neu)."""
    import gurobipy as gp
    from gurobipy import GRB
    name, i, L, mit_master, zeilen_merken, pk = job
    b, inst = zustaende(name), instanz(name)
    s, nm = int(b["s"][i]), int(b["n_master"][i])
    sz = szenario(name, s)
    P, T = pk["P"], pk["T"]
    t0 = time.perf_counter()
    H = np.full((len(L), len(P)), np.nan)            # 3 Punkte, mit B&C-Punkten (Paket BNC) 14
    H_obl = np.full(len(L), np.nan)
    Zs, Qs, PoolZ, PoolQ = [], [], [], []
    opt = np.zeros(len(L), bool)
    sek = np.zeros(len(L))
    for a, lam in enumerate(np.asarray(L, float)):
        t = time.perf_counter()
        e = sz.lagrange(-lam, 1.0, MILP_LIMIT)
        sek[a] = time.perf_counter() - t
        opt[a] = abs(e.wert - e.schranke) <= 1e-6 * max(1.0, abs(e.wert))
        H[a] = e.schranke + P @ lam - T
        H_obl[a] = e.wert + float(lam @ P[0]) - T[0]
        Zs.append(np.rint(e.x))
        Qs.append(e.yobj)
        if zeilen_merken:
            for zz, qq in e.pool:
                PoolZ.append(np.rint(zz))
                PoolQ.append(qq)
    aus = dict(name=name, i=i, H=H, H_obl=H_obl, z=np.asarray(Zs), qz=np.asarray(Qs), optimal=opt, sekunden=sek,
               pool_z=np.asarray(PoolZ).reshape(-1, inst.m), pool_q=np.asarray(PoolQ), s=s)
    if mit_master:
        ma, lb0 = _master(name, nm)
        G, mu, yneu, thneu = (np.zeros(len(L)), np.zeros(len(L)), np.zeros((len(L), inst.m)), np.zeros(len(L)))
        for a, lam in enumerate(np.asarray(L, float)):
            Lw = H[a, 0] - float(lam @ P[0]) + T[0]            # gültiger Achsenabschnitt (duale Schranke)
            zeile = ma.md.addLConstr(ma.theta[s] - gp.LinExpr([float(v) for v in lam], ma.x), GRB.GREATER_EQUAL, Lw)
            lb, x, th = ma.loesen()
            G[a], mu[a], yneu[a], thneu[a] = lb - lb0, zeile.Pi, x, th[s]
            ma.md.remove(zeile)
            ma.md.update()
        ma.md.dispose()
        aus.update(G=G, mu=mu, y_neu=yneu, theta_neu=thneu, lb0=lb0, p_s=float(inst.p[s]))
    aus["sekunden_gesamt"] = time.perf_counter() - t0
    return aus


# ---------------------------------------------------------------- B&C-Punkte (Paket BNC, `PLAN_BNC_PUNKTE.md`)
N_KIPP, N_POOL = 5, 5
POOL_ZEIT, POOL_GAP = 10.0, 0.01
BNC_ARTEN = ("R",) + tuple(f"K{j}" for j in range(1, N_KIPP + 1)) + tuple(f"M{j}" for j in range(1, N_POOL + 1))


def master_pool(name: str, n_master: int) -> tuple[list[np.ndarray], dict]:
    """Bis zu N_POOL beste ganzzahlige Lösungen des Master-MIPs aus den ersten n_master Zeilen (Lösungspool,
    PoolSearchMode 2, Zeitlimit POOL_ZEIT, MIPGap POOL_GAP, 1 Thread), beste zuerst, ohne Doppelte."""
    from gurobipy import GRB
    t0 = time.perf_counter()
    ma, _ = _master(name, n_master)
    md = ma.md
    for v in ma.x:
        v.VType = GRB.BINARY
    md.Params.PoolSolutions, md.Params.PoolSearchMode = N_POOL, 2
    md.Params.TimeLimit, md.Params.MIPGap = POOL_ZEIT, POOL_GAP
    md.optimize()
    Y: list[tuple] = []
    for k in range(md.SolCount):
        md.Params.SolutionNumber = k
        y = tuple(int(round(v)) for v in md.getAttr("Xn", ma.x))
        if y not in Y:
            Y.append(y)
    info = dict(status=int(md.Status), loesungen=len(Y), sekunden=time.perf_counter() - t0,
                luecke=float(md.MIPGap) if md.SolCount else float("nan"))
    md.dispose()
    return [np.asarray(y, float) for y in Y[:N_POOL]], info


def bnc_punkte_job(job: tuple) -> dict:
    """B&C-Punkte der Zustände einer (Instanz, Runde): R = ȳ = round(ŷ), K = ȳ mit Anlage j gekippt für die N_KIPP
    Anlagen mit ŷ_j am nächsten an 0,5 (Q_s exakt aus Block Q1: Q0 und Δ_j), M = Pool-Lösungen des Master-MIPs zu
    Rundenbeginn (kleinste Zeilenzahl der Runde; Q_s je Punkt und Szenario per Rekurs-MILP). θ̂_s(q) wie bei den
    Kernpunkten aus den Zeilen des Zustands; Nenner Q_s(q) − θ̂_s(q), gültig wie bisher. Rückgabe auch die Cache-Zeilen
    (s, q, Q_s(q)) aller Punkte (exakt, für das Ersatzmodell)."""
    name, runde, ks, idx, m, Q0, Dq = job
    inst, b = instanz(name), zustaende(name)
    Y, info = master_pool(name, int(min(int(b["n_master"][i]) for i in idx)))
    rek: dict[tuple, float] = {}
    t0 = time.perf_counter()

    def q_s(s, y):
        key = (s, tuple(np.rint(y).astype(int)))
        if key not in rek:
            rek[key] = szenario(name, s).rekurs_exakt(np.rint(y), MILP_LIMIT)
        return rek[key]

    n, K = len(idx), len(BNC_ARTEN)
    P = np.zeros((n, K, m), np.int8)
    T, Q, V = np.zeros((n, K)), np.full((n, K), np.nan), np.zeros((n, K), bool)
    cs, cz, cq = [], [], []
    for a, i in enumerate(idx):
        s, nm = int(b["s"][i]), int(b["n_master"][i])
        x = np.asarray(b["x"][i], float)[:m]
        ug = inst.szenario_untergrenze(s)
        yb = np.rint(x)
        pkte: list = [(yb, Q0[a])]
        for j in np.argsort(np.abs(x - 0.5), kind="stable")[:N_KIPP]:
            y2 = yb.copy()
            y2[j] = 1 - y2[j]
            pkte.append((y2, Q0[a] + Dq[a, j]))
        pkte += [None] * (1 + N_KIPP - len(pkte))
        pkte += [(y, q_s(s, y)) for y in Y] + [None] * (N_POOL - len(Y))
        for c, pq in enumerate(pkte):
            if pq is None or not np.isfinite(pq[1]):
                continue
            y, q = pq
            P[a, c], T[a, c], Q[a, c] = y, theta_dach(b, s, nm, y, ug), q
            V[a, c] = q - T[a, c] > NENNER_MIN * max(1.0, abs(q))
            cs.append(s)
            cz.append(y)
            cq.append(q)
    info.update(rekurs=len(rek), rekurs_s=time.perf_counter() - t0)
    return dict(name=name, runde=runde, ks=np.asarray(ks), P=P, T=T, Q=Q, V=V, info=info, cache_s=np.asarray(cs, int),
                cache_z=np.asarray(cz).reshape(-1, m), cache_q=np.asarray(cq, float))


def relativ(H: np.ndarray, D: np.ndarray, V: np.ndarray) -> np.ndarray:
    """h̃ = h / Nenner an gültigen Punkten, sonst NaN (H, D, V je Zustand × Punkt bzw. × Vorschlag × Punkt)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(V, H / D, np.nan)


def softmin(R: np.ndarray, tau: float, achse: int = -1) -> np.ndarray:
    """−τ log Σ exp(−min(r, 1)/τ) über die gültigen (nicht NaN) Einträge."""
    r = np.minimum(R, 1.0)
    w = np.where(np.isnan(r), -np.inf, -r / tau)
    mx = np.max(w, axis=achse, keepdims=True)
    leer = ~np.isfinite(mx)
    mx = np.where(leer, 0.0, mx)
    with np.errstate(divide="ignore", invalid="ignore"):
        v = -tau * (np.log(np.sum(np.exp(w - mx), axis=achse)) + np.squeeze(mx, achse))
    return np.where(np.squeeze(leer, achse), np.nan, v)


def treffer(name: str, i: int, h_anker: np.ndarray) -> np.ndarray | None:
    """(k, 2): Treffer ε = 0 und 1 % gegen das zertifizierte Maximum (None: Zustand nicht zertifiziert)."""
    from netz_sslp.analyse_funktion_dual import niveau, toleranz
    z = zertifikate(name).get(int(i))
    if z is None:
        return None
    h_hi = z[1]
    tol = toleranz(h_hi)
    return np.stack([h_anker >= niveau(h_hi, e) - tol for e in (0.0, 0.01)], -1)
