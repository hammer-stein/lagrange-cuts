"""Ridge-Pipeline, Stufe A.F: Ablation nach Merkmalsfamilien (RIDGE_PLAN.md; SSLP, Gurobi 10, 10.12.2026).

Zielvariable λ_c (Nutzerentscheid 10.12.; Label aus Schritt 1, `netz_sslp/ridge_daten/<lauf>`). Acht Modelle, geordnet
nach Zahl der Modellspalten (= Einfachheit): Familien C, C+A, C+A+B, C+A+B+D (Reihenfolge wie im Plan), je linear
(7/14/20/26 Spalten) und quadratisch (35/119/230/377). Ridge je Koordinate mit gemeinsamen Gewichten, 3 Faltungen über
Instanzen, α innen (`ridge.ausserhalb`).

Maße:
- **σ (Hauptmaß):** Abstand der Vorhersage außerhalb der Stichprobe zum Label λ_c, RMS über Koordinaten im slog-Raum,
  auf allen Trainingszuständen, je Runde 1 / 2–3 / ≥ 4 und alle;
- **G (Zusatz):** Mastergewinn des Cuts an der Vorhersage auf der Bewertungsstichprobe (500 Zustände), wie in A.ZV
  (`ridge_zv.bewerten`), relativ zu G(λ*).

Vorab-Regel (von Claude gesetzt 10.12.): Bezug ist das volle Modell (CABD_quad). Gewählt wird das einfachste Modell,
das (1) in σ über alle Runden und in σ über Runde ≥ 4 jeweils höchstens 2 % über dem vollen Modell liegt und (2) in ΣG
höchstens 1 % darunter. Das volle Modell erfüllt die Regel selbst, es wird also immer ein Modell gewählt.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_af alle <lauf1> [--parallel 8] [--teile 2] [--je N] [--label L]
  python -m netz_sslp.ridge_af alle --fortsetzen netz_sslp/ridge_af/<ordner>
  python -m netz_sslp.ridge_af bericht netz_sslp/ridge_af/<ordner>
  python -m netz_sslp.ridge_af schaetzen <lauf1>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np

from netz_sslp.ridge_daten import _speichern
from netz_sslp.ridge_zv import BEW_JE_PROBE, RUNDEN, _boot, _pool, daten

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_af"
ZIEL = "c"
FAMILIEN = ("C", "CA", "CAB", "CABD")
KONFIG = [f"{f}_{m}" for m in ("lin", "quad") for f in FAMILIEN]     # nach Spaltenzahl: 7 … 26, dann 35 … 377
SCHWELLE_SIGMA, SCHWELLE_G = 0.02, 0.01
S_JE_VORHERSAGE = 0.5                                                # A.ZV Mac 10.12.: Median 0,4 s (1 MILP + 1 LP)


def spalten_zahl(k: str) -> int:
    from netz_sslp.ridge_merkmale import familien_spalten
    f, m = k.split("_")
    p = len(familien_spalten(f))
    return p if m == "lin" else p + p * (p + 1) // 2


def modelle(ordner: Path, meta: dict) -> dict:
    from netz_sslp.ridge import ausserhalb
    from netz_sslp.ridge_merkmale import familien_spalten
    zl = daten(meta)
    rd = np.array([z["runde"] for z in zl])
    info = {}
    for k in KONFIG:
        t0 = time.time()
        f, m = k.split("_")
        alphas = ausserhalb(zl, familien_spalten(f), m, ZIEL)
        (ordner / "vorhersage" / k).mkdir(parents=True, exist_ok=True)
        for name in sorted({z["name"] for z in zl}):
            teil = [z for z in zl if z["name"] == name]
            _speichern(ordner / "vorhersage" / k / f"{name}.npz", idx=np.array([z["i"] for z in teil]),
                       u_hat=np.array([z["u_hat"] for z in teil]), sk=np.array([z["sk"] for z in teil]))
        sq = np.array([np.mean((z["u_hat"] - z[ZIEL]) ** 2) for z in zl])
        mm = np.array([len(z["u_hat"]) for z in zl])
        sig = {rn: float(np.sqrt(np.sum((sq * mm)[(rd >= lo) & (rd <= hi)]) / np.sum(mm[(rd >= lo) & (rd <= hi)])))
               for rn, lo, hi in RUNDEN if ((rd >= lo) & (rd <= hi)).any()}
        info[k] = dict(spalten=spalten_zahl(k), alphas={str(a): v for a, v in alphas.items()}, sigma=sig,
                       zeit_s=time.time() - t0)
        print(f"Modell {k} ({info[k]['spalten']} Spalten): α {alphas}, σ zu λ_c "
              + ", ".join(f"{rn} {v:.3f}" for rn, v in sig.items()) + f", {time.time() - t0:.0f} s", flush=True)
    return info


def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    mod = meta.get("modelle", {})
    zl = ["# Ridge-Pipeline, Stufe A.F: Ablation nach Merkmalsfamilien (Ziel λ_c)", "",
          f"Lauf `{ordner.name}`, {meta.get('rechner', '?')}, Daten aus `{meta['lauf1']}`"
          + (f" (Probe, {meta['je']} Zustände je Instanz, {BEW_JE_PROBE} bewertet)" if meta.get("je") else "")
          + f". Dauer {meta.get('zeit_s', float('nan')) / 60:.0f} min. Verfahren und Vorab-Regel im Kopf von "
          "`netz_sslp/ridge_af.py`.", "", "## σ zum Label λ_c (alle Trainingszustände, außerhalb der Stichprobe)", "",
          "| Modell | Spalten | " + " | ".join(f"Runde {rn}" for rn, _, _ in RUNDEN) + " | α je Faltung |",
          "|---|--:|" + "--:|" * len(RUNDEN) + "---|"]
    for k in KONFIG:
        i = mod.get(k, {})
        zl.append(f"| {k} | {i.get('spalten', '')} | " + " | ".join(f"{i.get('sigma', {}).get(rn, float('nan')):.3f}"
                                                               for rn, _, _ in RUNDEN) + f" | {i.get('alphas')} |")
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    if not R:
        (ordner / "ERGEBNIS.md").write_text("\n".join(zl + ["", "Noch keine Bewertung."]) + "\n", encoding="utf-8")
        return
    A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
    inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
    rd, Gs = A["runde"], A["G_stern"]
    zl += ["", "## Mastergewinn der Vorhersagen (Bewertungsstichprobe)", "",
           f"{len(rd)} Zustände auf {len(np.unique(inst))} Instanzen; ΣG/ΣG* mit G* = Gewinn des Cuts an λ*.", "",
           "| Modell | " + " | ".join(f"Runde {rn}" for rn, _, _ in RUNDEN) + " | G = 0 (Runde ≥ 4) |",
           "|---|" + "--:|" * len(RUNDEN) + "--:|"]
    G = {k: A["G"][:, j] for j, k in enumerate(KONFIG)}
    for k in KONFIG:
        zellen = []
        for rn, lo, hi in RUNDEN:
            w = (rd >= lo) & (rd <= hi)
            zellen.append(f"{np.sum(G[k][w]) / np.sum(Gs[w]):.3f}" if w.any() else "–")
        w4 = rd >= 4
        null = f"{np.mean(G[k][w4] <= 1e-9 * np.maximum(Gs[w4], 1)):.2f}" if w4.any() else "–"
        zl.append(f"| {k} | " + " | ".join(zellen) + f" | {null} |")
    # Vorab-Regel
    s_alle = {k: mod[k]["sigma"]["alle"] for k in KONFIG}
    s_4 = {k: mod[k]["sigma"].get("≥ 4", s_alle[k]) for k in KONFIG}
    sumG = {k: float(np.sum(G[k])) for k in KONFIG}
    k_g = KONFIG[-1]                                                 # Bezug: volles Modell
    b_a, b_4, b_g = s_alle[k_g], s_4[k_g], sumG[k_g]
    rng = np.random.default_rng(20261210)
    zl += ["", "## Vorab-Regel", "",
           f"Einfachstes Modell mit σ (alle und Runde ≥ 4) höchstens {SCHWELLE_SIGMA:.0%} über dem vollen Modell {k_g} "
           f"und ΣG höchstens {SCHWELLE_G:.0%} darunter.", "",
           "| Modell | σ alle / voll | σ ≥ 4 / voll | ΣG / voll | 90-%-Intervall ΣG (gegen voll) | erfüllt |",
           "|---|--:|--:|--:|--:|---|"]
    gewaehlt = None
    for k in KONFIG:
        rel, lo, hi = _boot(G[k_g], G[k], inst, rng)
        ok = s_alle[k] <= (1 + SCHWELLE_SIGMA) * b_a and s_4[k] <= (1 + SCHWELLE_SIGMA) * b_4 and \
            sumG[k] >= (1 - SCHWELLE_G) * b_g
        zl.append(f"| {k} | {s_alle[k] / b_a:.3f} | {s_4[k] / b_4:.3f} | {sumG[k] / b_g:.3f} | "
                  f"[{lo:+.1%}; {hi:+.1%}] | {'ja' if ok else 'nein'} |")
        if ok and gewaehlt is None:
            gewaehlt = k
    lb_abw = np.max(np.abs(A["lb0"] - A["lb0_gesp"]) / np.maximum(np.abs(A["lb0_gesp"]), 1.0))
    zl += ["", f"**Gewähltes Modell: {gewaehlt}.**", "", f"Prüfung: Master-Wiederaufbau größte relative Abweichung "
           f"{lb_abw:.1e}."]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


def alle(lauf1: Path | None, parallel: int, teile: int, je: int | None, label: str | None,
         fortsetzen: Path | None) -> None:
    if fortsetzen:
        ordner = fortsetzen.resolve()
        meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    else:
        lauf1 = lauf1.resolve()
        m1 = json.loads((lauf1 / "meta.json").read_text(encoding="utf-8"))
        if m1.get("je"):
            sys.exit("Lauf 1 ist eine Probe; A.F braucht den vollen Lauf 1")
        ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
        ordner.mkdir(parents=True)
        meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), lauf1=str(lauf1.relative_to(SSLP)),
                    instanzen=m1["instanzen"], je=je, teile=teile, ziel=ZIEL, ziele=list(KONFIG),
                    rechner=f"{platform.node()} ({platform.platform()})")
    teile = meta["teile"]

    def sichern():
        (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")

    sichern()
    t0 = time.time()
    inst = meta["instanzen"]
    if not all((ordner / "vorhersage" / k / f"{n}.npz").exists() for k in KONFIG for n in inst):
        meta["modelle"] = modelle(ordner, meta)
        sichern()
    fehler = _pool(ordner, [(f"bewertung_{n}_t{t}", ["bewerten", str(ordner), n, str(t), str(teile)])
                            for t in range(teile) for n in inst
                            if not (ordner / "bewertung" / f"{n}_t{t}.npz").exists()], parallel)
    meta["zeit_s"] = meta.get("zeit_s", 0.0) + time.time() - t0
    meta["fehler"] = fehler
    sichern()
    bericht(ordner)
    print(f"Lauf fertig: {ordner}" + (f" (Fehlschläge: {fehler})" if fehler else ""), flush=True)


def schaetzen(lauf1: Path) -> None:
    st = json.loads((lauf1 / "stichprobe.json").read_text(encoding="utf-8"))
    n = sum(len(v) for v in st.values())
    cpu = n * (len(KONFIG) + 1) * S_JE_VORHERSAGE
    print(f"Modelle: {len(KONFIG)} Ridges, zusammen etwa 1 min. Bewertung: {n} Zustände × {len(KONFIG) + 1} Cuts "
          f"(λ* und {len(KONFIG)} Vorhersagen) × {S_JE_VORHERSAGE} s = {cpu / 3600:.2f} CPU-h → Mac mit 8 Prozessen "
          f"etwa {cpu / 8 * 1.3 / 60 + 1:.0f} min.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "bericht", "schaetzen"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--teile", type=int, default=2)
    ap.add_argument("--je", type=int, default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--fortsetzen", type=Path, default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        alle(Path(a.rest[0]) if a.rest else None, a.parallel, a.teile, a.je, a.label, a.fortsetzen)
    elif a.modus == "bericht":
        bericht(Path(a.rest[0]).resolve())
    else:
        schaetzen(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
