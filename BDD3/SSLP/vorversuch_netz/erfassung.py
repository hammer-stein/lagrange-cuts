"""Vorversuch V, Schritt 1: Datenläufe im C&L-Nachbau (RstrMIP, LBC-Wurzel), nur beobachtend (PLAN.md).

Je Separation mit eingefügtem Cut werden erfasst: Anker x̂, θ̂_s, Benders-Steigung λ̂ und Q_s^LP(x̂), vorige
Lagrange-Steigung λ_prev (bis Fassung 1 `lam_vor`), Label λ_C&L = −π/π0, Anhebung des C&L-Cuts und nach jedem RstrMIP-Schritt, dazu ein
zusätzliches Szenario-MILP bei λ_ref (= λ_vor, sonst λ̂) und eines beim Mittel der vorigen Lagrange-Steigungen
der anderen Szenarien (gemittelter Cut nach Luo & Gao). Alle Zusatzrechnungen laufen auf eigenen Kopien der
Szenariomodelle, damit Warmstarts und Lösungspools des Wirts unberührt bleiben; kein Zusatzcut kommt in den Master.

Ab Fassung 2 (25.11.2026, Ordner `daten_v2/`) zusätzlich: die RstrMIP-Basis (gewählte Benders-Steigungen, gepolstert
auf B_max) mit den Gewichten β des C&L-Cuts (π = Σ β_k g_k), der Wert der Basis-Auswahl und der erzeugende Master des
Ankers (`n_master` = Zahl der Zeilen im Cut-Protokoll, als der Master x̂ lieferte, und sein Zielwert). Das
Cut-Protokoll des ganzen Laufs liegt einmal je Instanz in `cut_s`, `cut_art`, `cut_a`, `cut_b`, `cut_rhs`
(Zeile a·θ_s + bᵀx >= rhs); `master_am_anker` baut daraus den Master wieder auf (für Ziel c). Dazu der Zustand jeder
Separation: die MILP-Punkte des inneren Modells (`hist_daten`, `hist_s`) und die Benders-Steigungen (`steig_daten`,
`steig_s`), je Szenario nur anwachsend, einmal je Instanz; je Beispiel ihre Längen vor der Separation (`n_hist`,
`n_steig`) und die Indizes der gewählten Basis (`basis_idx`, −1 = leer). `separation_nachbauen` rechnet damit eine
Separation offline nach (Orakeltest, Start- und Zentrumsvarianten, bessere Labels). Erfasst werden auch
Separationen ohne Cut (`cut` = False; λ_C&L, a_C&L und L dort nan): Sie kosten MILPs. Mit `--ohne-vergleich`
entfallen die beiden Zusatz-MILPs (λ_ref, gemittelter Cut); die Bahn des Wirts ist dann zeitlich näher am Original.
`daten/` (Fassung 1, Vorversuch V1) bleibt unverändert. Zusätzliche Trainingsinstanzen `gen<seed>_<m>_<n>_50`
werden mit `daten.erzeugen` nach dem C&L-Schema gebaut (ZUSATZ, je Größe drei).

Aufruf (aus BDD3/SSLP, ab Fassung 2 mit Umgebung .venv-g10 = Gurobi 10.0.3; V1 lief unter ../PROX/.venv-bdd3 mit
Gurobi 13, das auf SSLP C&L RstrMIP verzerrt, siehe ERGEBNIS.md):
  python -m vorversuch_netz.erfassung alle [--parallel 4] [--zeit 2400] [--ohne-vergleich] [--ziel DIR]
  python -m vorversuch_netz.erfassung einzel <instanz> [--zeit 2400] [--ohne-vergleich] [--ziel DIR]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from sslp_wirte.benders import Zustand
from sslp_wirte.cl import KonfigCL, _separation, rstr_lag
from sslp_wirte.daten import Instanz, erzeugen, laden
from sslp_wirte.modell import Master, Szenario

ORDNER = Path(__file__).resolve().parent
DATEN = ORDNER / "daten"            # Fassung 1 (V1)
DATEN_V2 = ORDNER / "daten_v2"      # Fassung 2: mit Basis, β und Master-Stand
GROESSEN = [(20, 100), (30, 70), (40, 50), (50, 40)]
TEST = ["sslp1_20_100_50", "sslp2_30_70_50", "sslp3_40_50_50", "sslp1_50_40_50"]
ALLE = [f"sslp{k}_{m}_{n}_50" for (m, n) in GROESSEN for k in (1, 2, 3)]
ZUSATZ = [f"gen{101 + 3 * g + j}_{m}_{n}_50" for g, (m, n) in enumerate(GROESSEN) for j in range(3)]  # nur Training
TRAINING = [n for n in ALLE if n not in TEST] + ZUSATZ
MILP_LIMIT = 600.0


def hoehe(schranke: float, lam: np.ndarray, x: np.ndarray) -> float:
    """Cut θ_s >= Q*_s(−λ, 1) + λᵀx, Wert am Anker x̂."""
    return float(schranke + lam @ x)


def instanz(name: str) -> Instanz:
    """C&L-Instanz laden oder erzeugte Instanz gen<seed>_<m>_<n>_<S> nachbauen."""
    if name.startswith("gen"):
        seed, m, n, S = (int(v) for v in name[3:].split("_"))
        return erzeugen(m, n, S, seed=seed)
    return laden(name)


def separation_nachbauen(inst: Instanz, b, i: int, env, konfig: KonfigCL | None = None, richtungen=None,
                         start: np.ndarray | None = None):
    """Separation des Beispiels i offline wiederholen: gleiche Basis (oder `richtungen`), gleiches inneres Modell,
    gleicher Anker. Das Szenario-MILP läuft auf einem frischen Modell; ohne Warmstarts und Lösungspool des Wirts
    können Gleichstände anders aufgelöst werden. Mit `start` (λ) läuft das erste MILP dort, und λ kommt als
    zusätzliche Richtung in den Spann (NETZENTWURF.md). Gibt das Ergebnis von `_separation` zurück."""
    s = int(b["s"][i])
    hist = b["hist_daten"][b["hist_s"] == s][: int(b["n_hist"][i])]
    if richtungen is None:
        steig = b["steig_daten"][b["steig_s"] == s][: int(b["n_steig"][i])]
        richtungen = [steig[t].copy() for t in b["basis_idx"][i] if t >= 0]
    if start is not None:
        richtungen = list(richtungen) + [np.asarray(start, float)]
    z = SimpleNamespace(inst=inst, env=env, szen={s: Szenario(inst, s, env)}, n_unter=0)
    zeiten = dict(cut_lp=0.0, unter=0.0)
    return _separation(z, s, richtungen, [list(map(float, h)) for h in hist], b["x"][i].tolist(),
                       float(b["theta"][i]), konfig or KonfigCL(early=True), lambda: MILP_LIMIT, zeiten,
                       start=start)


def master_am_anker(inst: Instanz, b, i: int, env) -> Master:
    """Erzeugender Master des Beispiels i: Master-LP mit den ersten n_master Zeilen des Cut-Protokolls."""
    ma = Master(inst, env)
    for j in range(int(b["n_master"][i])):
        ma.cut_einfuegen(int(b["cut_s"][j]), float(b["cut_a"][j]), b["cut_b"][j], float(b["cut_rhs"][j]))
    ma.md.update()
    return ma


def einzel(name: str, zeit: float, ziel: Path = DATEN_V2, inst: Instanz | None = None, vergleich: bool = True) -> None:
    inst = inst or instanz(name)
    z = Zustand.aufbauen(inst, threads=1)
    kopie = [Szenario(inst, s, z.env) for s in range(inst.S)]       # eigene Modelle für alle Zusatz-MILPs
    prev: dict[int, np.ndarray] = {}
    zeilen: list[dict] = []
    hist_ref: dict[int, list] = {}

    def beobachter(ev: dict) -> None:
        hist_ref[ev["s"]] = ev["historie_s"]
        cut = bool(ev["cut"])
        s, x, th = ev["s"], np.asarray(ev["x"], float), float(ev["theta_s"])
        sz = kopie[s]
        q_lp, _, lam_hat = sz.benders(x)
        lam_prev = prev.get(s)
        lam_ref = lam_prev if lam_prev is not None else lam_hat
        a_ref = a_mit = zeit_ref = np.nan
        if vergleich and cut:
            t = time.time()
            e = sz.lagrange(-lam_ref, 1.0, MILP_LIMIT)
            zeit_ref = time.time() - t
            a_ref = hoehe(e.schranke, lam_ref, x) - th
        andere = [v for k, v in prev.items() if k != s]                 # gemittelter Cut (Luo & Gao), 1 MILP
        if vergleich and cut and andere:
            lam_mit = np.mean(andere, 0)
            a_mit = hoehe(sz.lagrange(-lam_mit, 1.0, MILP_LIMIT).schranke, lam_mit, x) - th
        pi, pi0 = np.asarray(ev["pi"], float), float(ev["pi0"])
        lam_cl = -pi / pi0 if cut else np.full(inst.m, np.nan)
        a_cl = (ev["L"] - pi @ x) / pi0 - th if cut else np.nan
        schritte = [((L - np.asarray(p) @ x) / p0 - th) if p0 > 1e-6 else np.nan for (L, p, p0) in ev["protokoll"]]
        zeilen.append(dict(s=s, runde=ev["runde"], cut=cut, grund=ev["grund"], x=x, theta=th, lam_hat=lam_hat, q_lp=q_lp,
                           lam_prev=lam_prev if lam_prev is not None else np.full(inst.m, np.nan),
                           hat_prev=lam_prev is not None, lam_ref=lam_ref, lam_cl=lam_cl, pi0=pi0, a_cl=a_cl,
                           a_ref=a_ref, a_mit=a_mit, a_schritt1=schritte[0] if schritte else np.nan,
                           a_schritte=schritte, n_schritte=ev["schritte"], zeit_cl=ev["milp_zeit"], zeit_ref=zeit_ref,
                           pi=pi, L=float(ev["L"]) if ev["L"] is not None else np.nan, basis=np.asarray(ev["basis"], float).reshape(-1, inst.m),
                           beta=np.asarray(ev["beta"], float), basis_wert=np.nan if ev["vorhersage"] is None
                           else float(ev["vorhersage"]), n_master=int(ev["n_master"]),
                           master_wert=float(ev["master_wert"]), n_hist=int(ev["n_hist"]),
                           n_steig=int(ev["n_steig"]), basis_idx=list(ev["basis_idx"])))
        if cut:
            prev[s] = lam_cl

    konfig = KonfigCL(early=True, zeitlimit=zeit)
    erg = rstr_lag(inst, konfig, beobachter=beobachter, zustand=z)
    ziel.mkdir(parents=True, exist_ok=True)
    E, smax = len(zeilen), max((len(r["a_schritte"]) for r in zeilen), default=1)
    bmax = max((len(r["beta"]) for r in zeilen), default=1)
    feld = lambda k: np.array([r[k] for r in zeilen])
    schritte = np.full((E, smax), np.nan)
    basis, beta = np.zeros((E, bmax, inst.m)), np.zeros((E, bmax))
    basis_idx = np.full((E, bmax), -1)
    for i, r in enumerate(zeilen):
        schritte[i, :len(r["a_schritte"])] = r["a_schritte"]
        basis[i, :len(r["basis"])], beta[i, :len(r["beta"])] = r["basis"], r["beta"]
        basis_idx[i, :len(r["basis_idx"])] = r["basis_idx"]
    cuts = z.master.cuts
    hs = sorted(hist_ref)
    hist_daten = np.array([h for s in hs for h in hist_ref[s]], float).reshape(-1, inst.m + 1)
    hist_s = np.concatenate([np.full(len(hist_ref[s]), s) for s in hs]) if hs else np.zeros(0, int)
    steig_daten = np.array([g for s in range(inst.S) for g in z.steigungen[s]], float).reshape(-1, inst.m)
    steig_s = np.concatenate([np.full(len(z.steigungen[s]), s) for s in range(inst.S)])
    np.savez_compressed(ziel / f"{name}.npz", **{k: feld(k) for k in zeilen[0] if k not in ("a_schritte", "basis", "beta", "basis_idx")},
                        a_schritte=schritte, basis=basis, beta=beta, basis_idx=basis_idx, hist_daten=hist_daten,
                        hist_s=hist_s, steig_daten=steig_daten, steig_s=steig_s, n_basis=np.array([len(r["beta"]) for r in zeilen]),
                        cut_s=np.array([c[0] for c in cuts]), cut_art=np.array([c[1] for c in cuts]),
                        cut_a=np.array([c[2] for c in cuts]), cut_b=np.array([c[3] for c in cuts]),
                        cut_rhs=np.array([c[4] for c in cuts]), m=inst.m, S=inst.S, fassung=2, vergleich=vergleich)
    (ziel / f"{name}.json").write_text(json.dumps(
        {k: erg[k] for k in ("instanz", "verfahren", "lp_schranke", "lb", "zeit", "runden", "abbruch", "verlauf")}
        | {"beispiele": E, "zeitlimit": zeit, "fassung": 2, "vergleich": vergleich}, indent=1, default=float))
    print(f"{name}: {E} Beispiele, Runden {erg['runden']}, LB {erg['lb']:.4f}, Abbruch {erg['abbruch']}, "
          f"{erg['zeit']:.0f} s", flush=True)


def alle(namen: list[str], parallel: int, zeit: float, ziel: Path = DATEN_V2, vergleich: bool = True) -> None:
    ziel.mkdir(parents=True, exist_ok=True)

    def eins(n):
        if (ziel / f"{n}.npz").exists():
            return f"{n}: vorhanden"
        befehl = [sys.executable, "-m", "vorversuch_netz.erfassung", "einzel", n, "--zeit", str(zeit), "--ziel", str(ziel)]
        with open(ziel / f"{n}.log", "w") as fh:
            r = subprocess.run(befehl + ([] if vergleich else ["--ohne-vergleich"]),
                               cwd=ORDNER.parent, stdout=fh, stderr=subprocess.STDOUT)
        return f"{n}: Rückgabe {r.returncode}, " + ((ziel / f"{n}.log").read_text().strip().splitlines()[-1:] or [""])[0]
    # Testinstanzen zuerst, damit die Auswertung früh möglich ist; danach Training
    with ThreadPoolExecutor(parallel) as ex:
        for zeile in ex.map(eins, namen):
            print(time.strftime("%H:%M:%S"), zeile, flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "einzel"])
    ap.add_argument("instanz", nargs="?")
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--zeit", type=float, default=2400.0)
    ap.add_argument("--ziel", type=Path, default=DATEN_V2)
    ap.add_argument("--ohne-vergleich", action="store_true", help="ohne Zusatz-MILPs (λ_ref, gemittelter Cut)")
    a = ap.parse_args()
    if a.was == "einzel":
        einzel(a.instanz, a.zeit, a.ziel, vergleich=not a.ohne_vergleich)
    else:
        alle(TEST + TRAINING if a.instanz is None else a.instanz.split(","), a.parallel, a.zeit, a.ziel,
             vergleich=not a.ohne_vergleich)


if __name__ == "__main__":
    main()
