"""Ridge-Pipeline, Stufe A.F2: neue Merkmalsfamilien E1–E7 einzeln zum Kern (RIDGE_PLAN.md; Mac, 10.12.2026).

Anlass: Diagnosen `ridge_diag/20261210-133258` – spät Lernfehler ≈ Testfehler (0,224 / 0,237), getrenntes Modell für
Runde ≥ 4 nicht besser, also fehlt Information in den Merkmalen (oder Entartung). Nutzerentscheid 10.12.: Kern = die in
A.F gewählten Familien A–D (alle 26 Spalten), immer dabei; jede neue Familie E1–E7 (`ridge_merkmale_e.py`) einzeln
zusätzlich. Alles andere wie in A.F: Ziel λ_c, Ridge quadratisch über alle Spalten (Kern + Familie), standardisiert,
3 Faltungen über Instanzen, α innen; Maße σ zum Label je Runde (alle Trainingszustände) und G des Cuts an der Vorhersage
auf der Bewertungsstichprobe (`ridge_zv.bewerten`). Zusätzlich der Lernfehler in Runde ≥ 4 (Prüfstein aus D3).

Vorab-Regel (von Claude gesetzt 10.12.): Eine Familie gilt als signifikante Verbesserung und kommt in die nächste Runde
(Kombinationen), wenn ΣG gegenüber dem Kern um mindestens 1 % steigt und das 90-%-Intervall des Cluster-Bootstraps über
Instanzen (2.000 Ziehungen) ganz über 0 liegt. σ und Lernfehler nur beschreibend.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_af2 alle <lauf1> [--parallel 8] [--teile 4] [--je N] [--label L]
  python -m netz_sslp.ridge_af2 alle --fortsetzen netz_sslp/ridge_af2/<ordner>
  python -m netz_sslp.ridge_af2 bericht netz_sslp/ridge_af2/<ordner>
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
from netz_sslp.ridge_zv import BEW_JE_PROBE, RUNDEN, _boot, _pool, daten, zustaende_zv

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_af2"
ZIEL = "c"
NEU = ("1", "2", "3", "4", "5", "6", "7")
KONFIG = ["kern"] + [f"kern_E{f}" for f in NEU]
SCHWELLE = 0.01


# ---------------------------------------------------------------- 1. neue Merkmale
def merkmale_e(ordner: Path, name: str, teil: int, teile: int) -> None:
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.ridge_merkmale_e import Verlauf, e_merkmale
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    b, idx, _, _ = zustaende_zv(meta, name)
    g = np.linspace(0, len(idx), teile + 1).round().astype(int)
    idx = idx[g[teil]:g[teil + 1]]
    inst, env = instanz(name), umgebung(1)
    v, szen = Verlauf(inst, b), {}
    t0 = time.time()
    X = []
    for a, i in enumerate(idx):
        s = int(b["s"][i])
        X.append(e_merkmale(inst, b, int(i), szen.setdefault(s, Szenario(inst, s, env)), v))
        if (a + 1) % 100 == 0:
            print(f"{name} Teil {teil}: {a + 1}/{len(idx)}, {time.time() - t0:.0f} s", flush=True)
    (ordner / "merkmale_e").mkdir(exist_ok=True)
    _speichern(ordner / "merkmale_e" / f"{name}_t{teil}.npz", idx=idx, X=np.array(X, dtype=np.float32))


def _e_laden(ordner: Path) -> dict[tuple[str, int], np.ndarray]:
    aus = {}
    for f in sorted((ordner / "merkmale_e").glob("*.npz")):
        if ".tmp" in f.name:
            continue
        M = np.load(f)
        n = f.stem.rsplit("_t", 1)[0]
        for i, X in zip(M["idx"], M["X"]):
            aus[(n, int(i))] = X.astype(float)
    return aus


# ---------------------------------------------------------------- 2. Modelle
def modelle(ordner: Path, meta: dict) -> dict:
    from netz_sslp.ridge import FALTEN, anpassen, faltung, form
    from netz_sslp.ridge_merkmale import NAMEN
    from netz_sslp.ridge_merkmale_e import E_FAMILIE
    zl = daten(meta)
    E = _e_laden(ordner)
    for z in zl:
        z["X"] = np.column_stack([z["X"], E[(z["name"], z["i"])]])
    F0 = len(NAMEN)
    rd = np.array([z["runde"] for z in zl])
    mm = np.array([len(z[ZIEL]) for z in zl])
    info = {}
    for k in KONFIG:
        t0 = time.time()
        sp = np.arange(F0) if k == "kern" else np.concatenate([np.arange(F0), F0 + np.flatnonzero(E_FAMILIE == k[-1])])
        sq_t, sq_l, n_l = np.zeros(len(zl)), np.zeros(len(zl)), np.zeros(len(zl))
        alphas = {}
        for f in FALTEN:
            L = [a for a, z in enumerate(zl) if faltung(z["name"]) != f]
            T = [a for a, z in enumerate(zl) if faltung(z["name"]) == f]
            r, al = anpassen([zl[a] for a in L], sp, "quad", ZIEL)
            alphas[str(f)] = al
            for a in T:
                zl[a]["u_hat"] = r(form(zl[a]["X"][:, sp], "quad"))
                sq_t[a] = np.mean((zl[a]["u_hat"] - zl[a][ZIEL]) ** 2)
            for a in L:
                sq_l[a] += np.mean((r(form(zl[a]["X"][:, sp], "quad")) - zl[a][ZIEL]) ** 2)
                n_l[a] += 1
        sq_l /= np.maximum(n_l, 1)
        (ordner / "vorhersage" / k).mkdir(parents=True, exist_ok=True)
        for name in sorted({z["name"] for z in zl}):
            teil = [z for z in zl if z["name"] == name]
            _speichern(ordner / "vorhersage" / k / f"{name}.npz", idx=np.array([z["i"] for z in teil]),
                       u_hat=np.array([z["u_hat"] for z in teil]), sk=np.array([z["sk"] for z in teil]))
        sig = lambda sq, w: float(np.sqrt(np.sum((sq * mm)[w]) / np.sum(mm[w])))
        info[k] = dict(spalten=len(sp), alphas=alphas, zeit_s=time.time() - t0,
                       sigma={rn: sig(sq_t, (rd >= lo) & (rd <= hi)) for rn, lo, hi in RUNDEN
                              if ((rd >= lo) & (rd <= hi)).any()},
                       lern4=sig(sq_l, rd >= 4) if (rd >= 4).any() else float("nan"))
        print(f"Modell {k} ({len(sp)} Merkmale): σ " + ", ".join(f"{a} {b:.3f}" for a, b in info[k]["sigma"].items())
              + f", Lernfehler ≥ 4 {info[k]['lern4']:.3f}, {time.time() - t0:.0f} s", flush=True)
    return info


# ---------------------------------------------------------------- Bericht
def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    mod = meta.get("modelle", {})
    from netz_sslp.ridge_merkmale_e import E_SPALTEN
    zl = ["# Ridge-Pipeline, Stufe A.F2: neue Familien einzeln zum Kern A–D (Ziel λ_c)", "",
          f"Lauf `{ordner.name}`, {meta.get('rechner', '?')}, Daten aus `{meta['lauf1']}`"
          + (f" (Probe, {meta['je']} Zustände je Instanz, {BEW_JE_PROBE} bewertet)" if meta.get("je") else "")
          + f". Dauer {meta.get('zeit_s', float('nan')) / 60:.0f} min (Merkmale "
          f"{meta.get('zeit_merkmale_s', float('nan')) / 60:.0f} min). Verfahren und Vorab-Regel im Kopf von "
          "`netz_sslp/ridge_af2.py`, Merkmale in `netz_sslp/ridge_merkmale_e.py`.", "",
          "Familien: " + "; ".join(f"E{f}: " + ", ".join(n for n, g in E_SPALTEN if g == f) for f in NEU) + ".", "",
          "## σ zum Label λ_c (alle Trainingszustände, außerhalb der Stichprobe) und Lernfehler", "",
          "| Modell | Merkmale | " + " | ".join(f"σ Runde {rn}" for rn, _, _ in RUNDEN) + " | Lernfehler ≥ 4 |",
          "|---|--:|" + "--:|" * len(RUNDEN) + "--:|"]
    for k in KONFIG:
        i = mod.get(k, {})
        zl.append(f"| {k} | {i.get('spalten', '')} | " + " | ".join(
            f"{i.get('sigma', {}).get(rn, float('nan')):.3f}" for rn, _, _ in RUNDEN) + f" | {i.get('lern4', float('nan')):.3f} |")
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    if R:
        A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
        inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
        rd, Gs = A["runde"], A["G_stern"]
        G = {k: A["G"][:, j] for j, k in enumerate(KONFIG)}
        zl += ["", "## Mastergewinn des Cuts an der Vorhersage (Bewertungsstichprobe)", "",
               f"{len(rd)} Zustände; ΣG/ΣG*.", "",
               "| Modell | " + " | ".join(f"Runde {rn}" for rn, _, _ in RUNDEN) + " | G = 0 (≥ 4) |",
               "|---|" + "--:|" * len(RUNDEN) + "--:|"]
        for k in KONFIG:
            c = []
            for rn, lo, hi in RUNDEN:
                w = (rd >= lo) & (rd <= hi)
                c.append(f"{G[k][w].sum() / Gs[w].sum():.3f}" if w.any() else "–")
            w4 = rd >= 4
            c.append(f"{np.mean(G[k][w4] <= 1e-9 * np.maximum(Gs[w4], 1)):.2f}" if w4.any() else "–")
            zl.append(f"| {k} | " + " | ".join(c) + " |")
        rng = np.random.default_rng(20261210)
        zl += ["", "## Vorab-Regel", "",
               f"Signifikant: ΣG gegenüber dem Kern mindestens {SCHWELLE:.0%} höher und 90-%-Intervall ganz über 0.", "",
               "| Familie | Änderung ΣG | 90-%-Intervall | ΣG Runde ≥ 4 | σ ≥ 4 gegen Kern | Lernfehler ≥ 4 gegen Kern | signifikant |",
               "|---|--:|--:|--:|--:|--:|---|"]
        weiter = []
        for k in KONFIG[1:]:
            rel, lo, hi = _boot(G["kern"], G[k], inst, rng)
            w4 = rd >= 4
            rel4 = G[k][w4].sum() / G["kern"][w4].sum() - 1 if w4.any() else float("nan")
            s4 = mod[k]["sigma"].get("≥ 4", float("nan")) / mod["kern"]["sigma"].get("≥ 4", float("nan")) - 1
            l4 = mod[k]["lern4"] / mod["kern"]["lern4"] - 1
            ok = rel >= SCHWELLE and lo > 0
            if ok:
                weiter.append(k[-2:])
            zl.append(f"| {k[-2:]} | {rel:+.1%} | [{lo:+.1%}; {hi:+.1%}] | {rel4:+.1%} | {s4:+.1%} | {l4:+.1%} | "
                      f"{'ja' if ok else 'nein'} |")
        zl += ["", f"**In die nächste Runde (Kombinationen): {', '.join(weiter) if weiter else 'keine Familie'}.**"]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


# ---------------------------------------------------------------- Ablauf
def alle(lauf1: Path | None, parallel: int, teile: int, je: int | None, label: str | None,
         fortsetzen: Path | None) -> None:
    if fortsetzen:
        ordner = fortsetzen.resolve()
        meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    else:
        lauf1 = lauf1.resolve()
        m1 = json.loads((lauf1 / "meta.json").read_text(encoding="utf-8"))
        if m1.get("je"):
            sys.exit("Lauf 1 ist eine Probe")
        ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
        ordner.mkdir(parents=True)
        meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), lauf1=str(lauf1.relative_to(SSLP)),
                    instanzen=m1["instanzen"], je=je, teile=teile, ziel=ZIEL, ziele=list(KONFIG),
                    rechner=f"{platform.node()} ({platform.platform()})")
    teile = meta["teile"]
    sichern = lambda: (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    sichern()
    t0 = time.time()
    inst = meta["instanzen"]
    fehler = _pool(ordner, [(f"merkmale_{n}_t{t}", ["merkmale", str(ordner), n, str(t), str(teile)])
                            for t in range(teile) for n in inst
                            if not (ordner / "merkmale_e" / f"{n}_t{t}.npz").exists()], parallel,
                   modul="netz_sslp.ridge_af2")
    meta["zeit_merkmale_s"] = meta.get("zeit_merkmale_s", 0.0) + time.time() - t0
    if fehler:
        meta["fehler"] = fehler
        sichern()
        sys.exit(f"Merkmale fehlgeschlagen: {fehler}")
    if not all((ordner / "vorhersage" / k / f"{n}.npz").exists() for k in KONFIG for n in inst):
        meta["modelle"] = modelle(ordner, meta)
        sichern()
    fehler = _pool(ordner, [(f"bewertung_{n}_t{t}", ["bewerten", str(ordner), n, str(t), "2"])
                            for t in range(2) for n in inst
                            if not (ordner / "bewertung" / f"{n}_t{t}.npz").exists()], parallel)
    meta["zeit_s"] = meta.get("zeit_s", 0.0) + time.time() - t0
    meta["fehler"] = fehler
    sichern()
    bericht(ordner)
    print(f"Lauf fertig: {ordner}" + (f" (Fehlschläge: {fehler})" if fehler else ""), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "merkmale", "bericht"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--teile", type=int, default=4)
    ap.add_argument("--je", type=int, default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--fortsetzen", type=Path, default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        alle(Path(a.rest[0]) if a.rest else None, a.parallel, a.teile, a.je, a.label, a.fortsetzen)
    elif a.modus == "merkmale":
        merkmale_e(Path(a.rest[0]), a.rest[1], int(a.rest[2]), int(a.rest[3]))
    else:
        bericht(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
