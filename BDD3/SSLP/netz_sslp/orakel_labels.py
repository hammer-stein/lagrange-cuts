"""Orakel-Labels λ* für Ziel a: jede erfasste Separation mit Cut offline bis zum (fast) optimalen Lagrange-Cut.

Beschluss 26.11.2026: λ* im GANZEN Raum R^m, nicht im Spann der C&L-Basis (ein Label im Basis-Spann würde die Basis
bevorzugen). Verfahren so nah wie möglich am Paper (Chen & Luedtke 2022, Code `daten/chen_luedtke/master.py`):
- `--art voll` (Standard): Separation wie C&L `IterativeLag`, ihr Verfahren im ganzen Raum, mit Level-Schritt
  (`iterlag_separation`). Paperwerte auf SSLP (RunSslp, Results_in_the_paper/*_IterLag_<δ>_1.0.txt): α = pi0Coef = 1,
  tol = 1e-6, δ = gapTol ∈ {0,001; 0,05; 0,5; 1}. Standard hier δ = 0,001 (engster Paperwert).
- `--art spann` (Vergleich): erfasste RstrMIP-Basis, Separation wie C&L `IterRstrLag` (ohne Level-Schritt, wie dort).
- Normierung Σ|π_i| + α·π0 <= 1. Mit π = −π0·λ ist der normierte Wert h(λ)/(‖λ‖₁ + α). Beschluss 26.11.2026:
  α = 10·‖c‖₁ (Standard, `--alpha-c 10`), einzige Abweichung vom Paper. Grund (Test an 5 Separationen): α = 1 (Paper,
  `--alpha 1`) straft große λ (‖λ_C&L‖₁ ~10³), der Cut ist 4–60 % schwächer als möglich und die Suche endet vor δ
  ("gleich"). α = 10·‖c‖₁ erreicht δ, liegt höchstens 0,3 % unter α = 1000·‖c‖₁ (≈ max_λ h(λ)) und wählt unter den
  fast gleich starken λ ein kleines; sehr großes α bläht λ auf (bis 10⁶) und wird numerisch instabil.
  Die Toleranz tol wirkt bei C&L auf die normierte Verletzung (UB < tol·(|θ̂|+1)); sie wird daher durch max(α, 1)
  geteilt, sonst bricht die Suche bei großem α vorzeitig ab. Für α = 1 bleibt sie wie im Paper.
- Achsenabschnitt = ObjBound des Szenario-MILP (gültig) statt ObjVal bei C&L, wie im ganzen Nachbau.
Ausgangszustand je Beispiel ist der erfasste Separationszustand (Anker x̂, θ̂_s, inneres Modell) aus
`vorversuch_netz/daten_v2` (Fassung 2); die Bahn bleibt also die des C&L-Nachbaus. Je Separation gilt ein Zeitbudget
(`--budget`); endet es vorher, bleibt der beste Kandidat (grund = "zeit").

Ausgabe je Arbeitseinheit (Instanz × Block) `<ziel>/<variante>/<instanz>_b<k>.npz`: idx (Beispiel in der
daten_v2-Datei), lam (λ*), h (Verletzung am Anker h(λ*) = Q_s(λ*) − λ*ᵀx̂ − θ̂_s), a_cl (zum Vergleich), lb/ub
(normierte Verletzung, untere/obere Schranke), pi0, milps, zeit, grund, cut. Vorhandene Einheiten werden
übersprungen (Fortsetzung nach Abbruch), geschrieben wird atomar.

Aufruf (aus BDD3/SSLP, Gurobi 10.0.3):
  python -m netz_sslp.orakel_labels alle   [--instanzen ...] [--art voll] [--alpha-c 10 | --alpha A] [--delta 0.001]
                                           [--budget 120] [--block 100] [--parallel 4] [--ziel DIR]
  python -m netz_sslp.orakel_labels probe  --stichprobe 100 [--seed 0] [Variante wie oben]   (Kostenmessung)
  python -m netz_sslp.orakel_labels bericht [--ziel DIR]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from sslp_wirte.cl import KonfigCL, _qsum, _separation
from sslp_wirte.modell import Szenario, umgebung
from vorversuch_netz.erfassung import DATEN_V2, ORDNER, TRAINING, instanz

SSLP = ORDNER.parent
ZIEL = SSLP / "netz_sslp" / "orakel_labels"


def variante(a) -> str:
    al = f"ac{a.alpha_c:g}" if a.alpha_c is not None else f"a{a.alpha:g}"
    return f"{a.art}_{al}_d{a.delta:g}"


def iterlag_separation(env, sz: Szenario, m: int, historie, x: np.ndarray, th: float, alpha: float, delta: float,
                       tol: float, zeit_rest, start: np.ndarray | None = None, skala: float | None = None) -> dict:
    """Separation im ganzen Raum wie C&L `IterativeLag` (master.py, Schleife je Szenario), Level-Methode:
    Schnittebenen-LP max L − πᵀx̂ − π0θ̂ mit Σ|π_i| + α·π0 <= 1 gegen das innere Modell; nach jedem Szenario-MILP
    der nächste Punkt als Projektion argmin ‖π − π̂‖² + (π0 − π̂0)² auf die Niveaumenge {LP-Ziel >= UB − 0,3·(UB − LB)}
    (QP mit Barrier, sonst Dual-Simplex, sonst Primal-Simplex). Ende bei UB − LB < δ·UB, UB − LB < 1e-6, nach 1000
    Schritten, bei gleichem Punkt bzw. nicht lösbarem QP, bei UB < tol·(|θ̂|+1) oder ohne Zeit. Einzige Abweichung:
    Achsenabschnitt = ObjBound des MILP (gültig) statt ObjVal, wie im ganzen Nachbau (sslp_wirte).
    `start` (optional, Steigung π mit π0 = 1, z. B. λ̄ der Szenarienmittel-Cuts): erster MILP-Punkt ist dieser Punkt,
    normiert auf Σ|π_i| + α·π0 = 1, statt der LP-Lösung; sonst unverändert (Standard None).
    `skala` κ (optional, 29.12.2026, skalenfreie Suche der vier Paket-C-Probleme): gleiche Aufgabe, gleiche Normierung,
    aber gerechnet mit ρ = κ·π0 statt π0. Bei großem α liegt π0 ≤ 1/α sonst unter den Gurobi-Toleranzen (CFL-S:
    α = 6·10⁶, π0 ~10⁻⁷, λ = π/π0 unbestimmt). Das MILP läuft homogen mit (κπ, ρ), sein Wert wird durch κ geteilt.
    Der Abbruch UB < tol·(|θ̂|+1) gilt dann in Einheiten von h: UB < tol·(|θ̂|+1)·π̂0 (normierte Verletzung = h·π0),
    sonst bricht etwa der Ersatzweg α = 1 bei großem ‖λ‖ ab, obwohl h ≈ θ̂ ist. Ohne `skala` alles wie bisher."""
    kappa = 1.0 if skala is None else float(skala)
    md = gp.Model(env=env)
    pi0 = md.addVar(lb=0.0)                       # mit `skala`: ρ = κ·π0 (sonst κ = 1, ρ = π0)
    lpi = md.addVar(lb=-GRB.INFINITY)
    pi = [md.addVar(lb=-GRB.INFINITY) for _ in range(m)]
    betrag = [md.addVar(lb=0.0) for _ in range(m)]
    for i in range(m):
        md.addConstr(pi[i] <= betrag[i])
        md.addConstr(-pi[i] <= betrag[i])
    md.addConstr(gp.quicksum(betrag) + (alpha / kappa) * pi0 <= 1)
    ziel = -_qsum(x, pi) + lpi - pi0 * (th / kappa)
    md.setObjective(ziel, GRB.MAXIMIZE)
    for coef in historie:
        md.addConstr(lpi <= _qsum(coef[:m], pi) + (coef[m] / kappa) * pi0)
    md.update()
    md.optimize()
    pi_hat, pi0_hat = np.array(md.getAttr("X", pi)), pi0.X
    if start is not None:
        pi0_hat = kappa / (float(np.abs(start).sum()) + alpha)
        pi_hat = np.asarray(start, dtype=float) * (pi0_hat / kappa)
    pi_best, pi0_best, l_best = pi_hat.copy(), pi0_hat, None
    lb, ub, lpi_alt, schritte, grund = -float("inf"), float("inf"), float("inf"), 0, "zeit"
    while zeit_rest() > 0:
        schritte += 1
        if ub < tol * (abs(th) + 1) * (1.0 if skala is None else pi0_hat / kappa):
            grund = "ub_klein"
            break
        try:                                      # mit `skala` homogen: L(κπ, ρ) = κ·L(π, π0)
            e = sz.lagrange(pi_hat if skala is None else kappa * pi_hat, pi0_hat, zeit_rest())
        except RuntimeError as f:                 # 31.12.2026: keine MILP-Lösung in der Restzeit (Status 9, Zeitlimit):
            if "keine Lösung (Status 9)" not in str(f):      # Suche endet wie bei Zeitablauf mit dem besten Stand
                raise
            break
        schranke = e.schranke if skala is None else e.schranke / kappa
        for xp, yp in e.pool:
            md.addConstr(lpi <= _qsum(xp, pi) + (yp / kappa) * pi0)
        md.addConstr(lpi <= _qsum(e.x, pi) + (e.yobj / kappa) * pi0)
        luecke = schranke - pi0_hat * (th / kappa) - float(pi_hat @ x)
        if luecke > lb:
            lb, pi_best, pi0_best, l_best = luecke, pi_hat.copy(), pi0_hat / kappa, schranke
        md.update()
        md.optimize()
        ub = md.ObjVal
        if ub - lb < delta * ub or ub - lb < 1e-6 or schritte > 1000:
            grund = "delta"
            break
        niveau = md.addConstr(ziel >= ub - 0.3 * (ub - lb))
        md.setObjective(gp.quicksum((pi[i] - pi_hat[i]) * (pi[i] - pi_hat[i]) for i in range(m))
                        + (pi0 - pi0_hat) * (pi0 - pi0_hat), GRB.MINIMIZE)
        geloest = False
        for methode in (2, 1, 0):
            md.Params.Method = methode
            md.optimize()
            if md.Status == GRB.OPTIMAL:
                geloest = True
                break
        pi_alt, pi0_alt = pi_hat, pi0_hat
        if geloest:
            pi_hat, pi0_hat = np.array(md.getAttr("X", pi)), pi0.X
        if not geloest or (np.max(np.abs(pi_hat - pi_alt)) < 1e-10 and abs(pi0_hat - pi0_alt) < 1e-10
                           and abs(lpi.X - lpi_alt) < 1e-10):
            grund = "gleich" if geloest else "qp"
            break
        lpi_alt = lpi.X
        md.remove(niveau)
        md.setObjective(ziel, GRB.MAXIMIZE)
        md.Params.Method = -1
        md.update()
    md.dispose()
    cut = l_best is not None and pi0_best > 1e-6 and lb / pi0_best >= tol * (abs(th) + 1)
    return dict(cut=cut, pi=pi_best, pi0=pi0_best, L=l_best, verletzung=lb, ub=ub, protokoll=[None] * schritte,
                grund=grund)


def orakel(inst, b, i: int, env, art: str, alpha: float, delta: float, budget: float) -> dict:
    """Separation des Beispiels i bis zur Toleranz δ: im ganzen Raum wie C&L `IterativeLag` (art = "voll") oder im
    erfassten Spann wie C&L `IterRstrLag` (art = "spann", ohne Level-Schritt wie dort)."""
    s = int(b["s"][i])
    x, th = b["x"][i], float(b["theta"][i])
    hist = [list(map(float, h)) for h in b["hist_daten"][b["hist_s"] == s][: int(b["n_hist"][i])]]
    tol = 1e-6 / max(alpha, 1.0)
    sz = Szenario(inst, s, env)
    t0 = time.time()
    rest = lambda: max(budget - (time.time() - t0), 0.0)
    if art == "voll":
        e = iterlag_separation(env, sz, inst.m, hist, x, th, alpha, delta, tol, rest)
    else:
        steig = b["steig_daten"][b["steig_s"] == s][: int(b["n_steig"][i])]
        richtungen = [steig[t].copy() for t in b["basis_idx"][i] if t >= 0]
        z = SimpleNamespace(inst=inst, env=env, szen={s: sz}, n_unter=0)
        e = _separation(z, s, richtungen, hist, x.tolist(), th, KonfigCL(early=True, delta=delta, alpha=alpha, tol=tol),
                        rest, dict(cut_lp=0.0, unter=0.0))
    zeit = time.time() - t0
    pi, pi0 = np.asarray(e["pi"], float), float(e["pi0"])
    ok = e["L"] is not None and pi0 > 1e-12
    return dict(lam=-pi / pi0 if ok else np.full(inst.m, np.nan),
                h=(e["L"] - pi @ x) / pi0 - th if ok else np.nan, lb=float(e["verletzung"]), ub=float(e["ub"]),
                pi0=pi0, milps=len(e["protokoll"]), zeit=zeit, grund=e["grund"], cut=bool(e["cut"]))


def einheit(name: str, idx: list[int], aus: Path, art: str, alpha_c, alpha: float, delta: float, budget: float) -> None:
    b = np.load(DATEN_V2 / f"{name}.npz")
    inst, env = instanz(name), umgebung(1)
    al = alpha_c * float(np.abs(inst.c).sum()) if alpha_c is not None else alpha
    zeilen = [orakel(inst, b, i, env, art, al, delta, budget) for i in idx]
    feld = lambda k: np.array([r[k] for r in zeilen])
    tmp = aus.with_name(aus.stem + ".tmp.npz")
    np.savez_compressed(tmp, idx=np.array(idx), a_cl=b["a_cl"][idx], runde=b["runde"][idx], s=b["s"][idx],
                        alpha=al, delta=delta, budget=budget, art=art, **{k: feld(k) for k in zeilen[0]})
    os.replace(tmp, aus)


def einheiten(a) -> list[tuple[str, list[int], str]]:
    """(Instanz, Beispiel-Indizes, Dateiname) je Arbeitseinheit."""
    cuts = {n: np.flatnonzero(np.load(DATEN_V2 / f"{n}.npz")["cut"]) for n in a.instanzen}
    if a.was == "probe":
        alle = [(n, int(i)) for n in a.instanzen for i in cuts[n]]
        wahl = np.random.default_rng(a.seed).choice(len(alle), size=min(a.stichprobe, len(alle)), replace=False)
        je = {}
        for w in sorted(wahl):
            je.setdefault(alle[w][0], []).append(alle[w][1])
        return [(n, ix, f"{n}_probe.npz") for n, ix in je.items()]
    return [(n, cuts[n][k:k + a.block].tolist(), f"{n}_b{k // a.block:03d}.npz")
            for n in a.instanzen for k in range(0, len(cuts[n]), a.block)]


def bericht(ziel: Path) -> str:
    zeilen = ["| Variante | Separationen | MILPs Mittel / Median / p90 | Zeit je Sep. Mittel / p90 (s) | Gründe |"
              " h*/a_C&L Median (p10–p90) | Anteil h* ≥ a_C&L | rel. Lücke (ub−lb)/ub Median | ‖λ*‖₁ Median |"
              " Hochrechnung 15.467 Sep. (CPU-h) |", "|---|--:|---|---|---|---|--:|--:|--:|--:|"]
    for d in sorted(p for p in ziel.iterdir() if p.is_dir()):
        fs = sorted(f for f in d.glob("*.npz") if not f.name.endswith(".tmp.npz"))
        if not fs:
            continue
        r = [np.load(f) for f in fs]
        cat = lambda k: np.concatenate([x[k] for x in r])
        M, T, H, A, lb, ub = cat("milps"), cat("zeit"), cat("h"), cat("a_cl"), cat("lb"), cat("ub")
        L1 = np.concatenate([np.abs(x["lam"]).sum(1) for x in r])          # m je Instanz verschieden
        g, n = np.unique(cat("grund"), return_counts=True)
        q = H / A
        rl = (ub - lb) / np.maximum(np.abs(ub), 1e-12)
        zeilen.append(f"| {d.name} | {len(M)} | {M.mean():.1f} / {np.median(M):.0f} / {np.quantile(M, .9):.0f} | "
                      f"{T.mean():.1f} / {np.quantile(T, .9):.1f} | {', '.join(f'{a} {b}' for a, b in zip(g, n))} | "
                      f"{np.nanmedian(q):.2f} ({np.nanquantile(q, .1):.2f}–{np.nanquantile(q, .9):.2f}) | "
                      f"{np.nanmean(H >= A * (1 - 1e-6)):.2f} | {np.nanmedian(rl):.3f} | "
                      f"{np.nanmedian(L1):.3g} | {T.mean() * 15467 / 3600:.1f} |")
    return "\n".join(zeilen)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "probe", "bericht", "einheit"])
    ap.add_argument("--instanzen", nargs="+", default=TRAINING)
    ap.add_argument("--art", choices=["voll", "spann"], default="voll")
    ap.add_argument("--alpha-c", type=float, default=10.0, help="α = F·‖c‖₁ (Standard 10)")
    ap.add_argument("--alpha", type=float, default=None, help="festes α statt --alpha-c (Paper: 1)")
    ap.add_argument("--delta", type=float, default=0.001)
    ap.add_argument("--budget", type=float, default=120.0, help="Zeitbudget je Separation (s)")
    ap.add_argument("--block", type=int, default=100)
    ap.add_argument("--stichprobe", type=int, default=100)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--ziel", type=Path, default=ZIEL)
    ap.add_argument("--name", help=argparse.SUPPRESS)
    ap.add_argument("--idx", help=argparse.SUPPRESS)
    ap.add_argument("--aus", type=Path, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.alpha is not None:
        a.alpha_c = None
    if a.was == "bericht":
        print(bericht(a.ziel))
        return
    if a.was == "einheit":
        einheit(a.name, json.loads(a.idx), a.aus, a.art, a.alpha_c, a.alpha, a.delta, a.budget)
        return
    ordner = a.ziel / (variante(a) + ("_probe" if a.was == "probe" else ""))
    ordner.mkdir(parents=True, exist_ok=True)
    arbeit = [e for e in einheiten(a) if not (ordner / e[2]).exists()]
    print(f"{time.strftime('%H:%M:%S')} {ordner.name}: {len(arbeit)} Einheiten offen", flush=True)
    opt = ["--art", a.art, "--delta", str(a.delta), "--budget", str(a.budget)] + (
        ["--alpha-c", str(a.alpha_c)] if a.alpha_c is not None else ["--alpha", str(a.alpha)])

    def eins(e):
        n, ix, datei = e
        t = time.time()
        r = subprocess.run([sys.executable, "-m", "netz_sslp.orakel_labels", "einheit", "--name", n,
                            "--idx", json.dumps(ix), "--aus", str(ordner / datei)] + opt,
                           cwd=SSLP, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=os.environ | {"PYTHONUTF8": "1"})      # Windows: sonst Codepage statt UTF-8
        fehler = "" if r.returncode == 0 else " FEHLER\n" + r.stderr[-2000:]
        print(f"{time.strftime('%H:%M:%S')} {datei}: {len(ix)} Sep., {time.time() - t:.0f} s{fehler}", flush=True)
    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(eins, arbeit))
    print(bericht(a.ziel))


if __name__ == "__main__":
    main()
