"""Warum braucht der B&C mit den Cuts der λ-Köpfe mehr Knoten als mit Netz 2? (16.12.2026, nach Paket BNCP)

Befund aus den dichten Ständen `gesamtzeit/laeufe/20261216-174542_bncp_S`: bei gleicher Lücke (L0,75, L1) und gleich
vielen Cuts prüft der B&C mit U-B etwa 2,9-mal so viele ganzzahlige Kandidaten wie mit Netz 2; je Kandidat ist alles
gleich (Knoten, Lazy-Cuts, Zeitaufteilung). Der B&C (`kipppunkt/bnc.py`) muss jeden ganzzahligen Punkt y mit
Masterwert f(y) = c·y + Σ_s p_s θ̂_s(y) < z* besuchen und abschneiden. Dieses Werkzeug misst die Masters an den Ständen:

- offen: Zahl der ganzzahligen y mit f(y) < z* (Gurobi-Pool, PoolSearchMode 2, Kappe KAPPE), dazu ihr
  Hamming-Abstand zu x* (Optimum);
- Tiefe: mittlere relative Unterschätzung (z* − f(y)) / |z*| an allen Nachbarn von x* im Abstand 1 und 2;
- Stütze am Optimum: (z* − f(x*)) / |z*|;
- Cuts: Zahl je Szenario, Steilheit ‖b‖₁ / a, Art.

Stände (Zahl der Cuts n) aus den bnc_<n>.jsonl des S-Laufs, Cuts aus den cuts.npz des O-Laufs (erste n Zeilen, wie
`kipppunkt.bnc._master`).

Aufruf (aus BDD3/SSLP): python -m netz_sslp.analyse_offen <O-Lauf> <S-Lauf> [--arme a,b] [--instanzen …] [--prozesse 8]
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
KAPPE = 5000
POOL_ZEIT = 120.0
STAENDE = ("L0.75", "L1")


def staende_n(s_lauf: Path, arm: str, inst: str) -> tuple[dict[str, int], float | None, list | None]:
    """Stände (Ziel → n) und z*, x* aus den optimal gelösten B&C-Zeilen des S-Laufs (gen-Instanzen haben keine Tabelle).
    Liest bnc_<n>.jsonl (S-Lauf) und bnc.jsonl (O-Lauf, Nachtlauf 2: S-Lauf = O-Lauf, Stände paper, 0.25, u0.25k2)."""
    out, zs, xs = {}, None, None
    for f in sorted((s_lauf / arm / inst).glob("bnc*.jsonl")):
        for z in map(json.loads, f.read_text(encoding="utf-8").splitlines()):
            if z.get("optimal") and z.get("bnc_x") is not None:
                zs, xs = float(z["bnc_wert"]), z["bnc_x"]
            for zi in z.get("ziele", []):
                if str(zi) in STAENDE:
                    out[str(zi)] = int(z["n"])
    return out, zs, xs


def masterwert(inst, cuts: dict, n: int, Y: np.ndarray, lb_s: np.ndarray) -> np.ndarray:
    """f(y) für die Zeilen von Y (k, m), aus den ersten n Cuts."""
    s, a, b, r = cuts["s"][:n], cuts["a"][:n], cuts["b"][:n], cuts["rhs"][:n]
    f = Y @ inst.c
    unzul = np.zeros(len(Y), bool)
    for sz in range(inst.S):
        k = (s == sz)
        th = np.full(len(Y), lb_s[sz])
        if k.any():
            ak, bk, rk = a[k], b[k], r[k]
            pos = ak > 1e-12
            if pos.any():
                th = np.maximum(th, ((rk[pos][None, :] - Y @ bk[pos].T) / ak[pos][None, :]).max(1))
            if (~pos).any():                       # reine x-Zeilen
                unzul |= ((Y @ bk[~pos].T) < rk[~pos][None, :] - 1e-9).any(1)
        f = f + inst.p[sz] * th
    f[unzul] = np.inf
    return f


def offen_pool(inst, cuts: dict, n: int, zs: float) -> dict:
    import gurobipy as gp
    from gurobipy import GRB
    from kipppunkt.bnc import _master
    from sslp_wirte.modell import umgebung
    env = umgebung(1)
    md, theta, x = _master(inst, env, cuts, n, binaer=True)
    lb_s = [-float(sum(inst.q[i, :].max() * inst.h[i, s] for i in range(inst.n))) for s in range(inst.S)]
    for sz in range(inst.S):
        theta[sz].LB = lb_s[sz]
    md.addLConstr(md.getObjective() <= zs - 1e-7 * abs(zs))
    md.Params.PoolSearchMode = 2
    md.Params.PoolSolutions = KAPPE
    md.Params.TimeLimit = POOL_ZEIT
    md.Params.OutputFlag = 0
    md.optimize()
    pts = []
    for k in range(md.SolCount):
        md.Params.SolutionNumber = k
        pts.append([int(round(v)) for v in md.getAttr("Xn", x)])
    return dict(status=int(md.Status), offen=len(pts), gekappt=len(pts) >= KAPPE or md.Status != GRB.OPTIMAL,
                punkte=np.array(pts, np.int8).reshape(-1, inst.m))


def _staende_setzen(st: tuple) -> None:                 # Windows: Kindprozesse erben globale Werte nicht
    global STAENDE
    STAENDE = st


def job(args) -> dict:
    o_lauf, s_lauf, arm, name = args
    sys.path.insert(0, str(SSLP))
    from sslp_wirte.daten import laden
    inst = laden(name)
    st_n, zs, xs = staende_n(s_lauf, arm, name)
    for lauf in (s_lauf, o_lauf):                       # z*, x* aus einem anderen Arm, wenn dieser keinen optimalen Stand hat
        for f in sorted(lauf.glob(f"*/{name}/bnc*.jsonl")):
            for z in map(json.loads, f.read_text(encoding="utf-8").splitlines()):
                if zs is None and z.get("optimal") and z.get("bnc_x") is not None:
                    zs, xs = float(z["bnc_wert"]), z["bnc_x"]
    if zs is None:
        raise RuntimeError(f"{arm} {name}: kein optimaler B&C-Stand für z*, x*")
    xs = np.array(xs, float)
    cuts = dict(np.load(o_lauf / arm / name / "cuts.npz"))
    lb_s = np.array([-float(sum(inst.q[i, :].max() * inst.h[i, s] for i in range(inst.n))) for s in range(inst.S)])
    nb1 = np.array([np.where(np.arange(inst.m) == j, 1 - xs, xs) for j in range(inst.m)])
    nb2 = np.array([np.where(np.isin(np.arange(inst.m), [i, j]), 1 - xs, xs)
                    for i, j in itertools.combinations(range(inst.m), 2)])
    erg = dict(arm=arm, inst=name, m=inst.m, z_stern=zs, staende={})
    for st, n in st_n.items():
        f_opt = masterwert(inst, cuts, n, xs[None, :], lb_s)[0]
        f1, f2 = masterwert(inst, cuts, n, nb1, lb_s), masterwert(inst, cuts, n, nb2, lb_s)
        po = offen_pool(inst, cuts, n, zs)
        ham = np.abs(po["punkte"] - xs[None, :]).sum(1) if po["offen"] else np.zeros(0)
        s, a, b = cuts["s"][:n], cuts["a"][:n], cuts["b"][:n]
        steil = np.abs(b).sum(1) / np.maximum(a, 1e-12)
        erg["staende"][st] = dict(
            n=n, stuetze_opt=float((zs - f_opt) / abs(zs)),
            tiefe1=float(np.mean(np.clip((zs - f1) / abs(zs), 0, None))), offen1=int((f1 < zs).sum()),
            tiefe2=float(np.mean(np.clip((zs - f2) / abs(zs), 0, None))), offen2=int((f2 < zs).sum()),
            offen=po["offen"], gekappt=po["gekappt"], pool_status=po["status"],
            hamming_median=float(np.median(ham)) if len(ham) else None,
            hamming_hist=np.bincount(ham.astype(int), minlength=inst.m + 1).tolist() if len(ham) else [],
            cuts_je_szen=float(n / inst.S), steil_median=float(np.median(steil[a > 1e-12])),
            arten={int(k): int(v) for k, v in zip(*np.unique(cuts["art"][:n], return_counts=True))})
    return erg


def main():
    global STAENDE
    ap = argparse.ArgumentParser()
    ap.add_argument("o_lauf", type=Path)
    ap.add_argument("s_lauf", type=Path)
    ap.add_argument("--arme", default="reih_zent_b0.05_netz_szen,reih_zent_b0.05_netz_szen_U-B")
    ap.add_argument("--instanzen", default=None)
    ap.add_argument("--prozesse", type=int, default=8)
    ap.add_argument("--aus", type=Path, default=None)
    ap.add_argument("--staende", default=",".join(STAENDE), help="Ziele der Stände, z. B. paper,0.25,u0.25k2")
    a = ap.parse_args()
    STAENDE = tuple(a.staende.split(","))
    o, s = a.o_lauf.resolve(), a.s_lauf.resolve()
    arme = a.arme.split(",")
    namen = a.instanzen.split(",") if a.instanzen else sorted(p.name for p in (o / arme[0]).iterdir() if p.is_dir())
    jobs = [(o, s, arm, n) for n in namen for arm in arme if (o / arm / n / "cuts.npz").exists()]
    print(f"{len(jobs)} Jobs", flush=True)
    with ProcessPoolExecutor(a.prozesse, initializer=_staende_setzen, initargs=(STAENDE,)) as ex:
        erg = list(ex.map(job, jobs))
    aus = a.aus or (o / "analyse_offen.json")
    aus.write_text(json.dumps(erg, indent=1), encoding="utf-8")
    for e in erg:
        for st, d in e["staende"].items():
            print(f"{e['inst'][:6]} {e['arm'][-12:]:>12s} {st:5s} n {d['n']:5d} offen {d['offen']:5d}"
                  f"{'+' if d['gekappt'] else ' '} Ham {d['hamming_median']} offen1 {d['offen1']:2d}/{e['m']} "
                  f"offen2 {d['offen2']:4d} Tiefe1 {d['tiefe1']:.4f} Tiefe2 {d['tiefe2']:.4f} "
                  f"Stütze {d['stuetze_opt']:.5f} steil {d['steil_median']:.1f}", flush=True)
    print(aus)


if __name__ == "__main__":
    main()
