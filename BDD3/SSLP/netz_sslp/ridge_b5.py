"""Ridge-Pipeline, Stufe B5: Familien schrittweise zum Kern auf einer vierten, unbenutzten Stichprobe
(RIDGE_PLAN.md; Mac, 10.12.2026, Nutzerauftrag).

Stufen: Kern → K + E7 → K + E37 → K + E367 → K + E3467. Vierte Stichprobe: Trainingszustände ohne die Stichproben aus
Schritt 1, B2/B3 und B4, je Instanz gleich viele, Seed 20261214. Modelle wie `ridge_af2_kombi.modelle` (Ziel λ_c,
quadratisch, 3 Faltungen über Instanzen); Kern aus dem Kombi-Lauf, K + E7 aus A.F2, K + E3467 aus B3, K + E37 und
K + E367 hier angepasst. Bewertung wie B2 (`ridge_b2.bewerten`: Z3 um die Vorhersage, Mastergewinn G).

Regel (Nutzer 10.12., vor dem Lauf): gewählt wird die Stufe, die noch zu einer Verbesserung führt, auch wenn nur leicht.
Umsetzung: von Kern aus wird zur nächsten Stufe gegangen, solange deren ΣG (alle Runden) über dem der aktuellen Stufe
liegt; die erste Stufe ohne Verbesserung beendet die Folge. Bootstrap-Intervalle nur beschreibend.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_b5 alle [--parallel 8] [--teile 2]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import time
from pathlib import Path

import numpy as np

from netz_sslp.ridge_daten import zustaende
from netz_sslp.ridge_zv import RUNDEN, _boot, _pool

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_b5"
N = "netz_sslp/"
LAUF1 = N + "ridge_daten/20261209-222232"
KOMBI = N + "ridge_af2/20261210-142521_kombi_E13467"
AF2 = N + "ridge_af2/20261210-135330"
B3 = N + "ridge_b3/20261210-145832"
B4 = N + "ridge_b4/20261210-154607"
STUFEN = ["kern", "E7", "E37", "E367", "E3467"]


def vierte_stichprobe() -> dict[str, list[int]]:
    alt = json.loads((SSLP / LAUF1 / "stichprobe.json").read_text(encoding="utf-8"))
    weg = [json.loads((SSLP / o / "stichprobe_frisch.json").read_text(encoding="utf-8")) for o in (B3, B4)]
    aus = {}
    for n, name in enumerate(sorted(alt)):
        _, idx, _, _ = zustaende(name, None)
        frei = np.setdiff1d(idx, alt[name] + weg[0][name] + weg[1][name])
        aus[name] = sorted(int(v) for v in np.random.default_rng([20261214, n]).choice(frei, len(alt[name]), replace=False))
    return aus


def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
    inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
    rd, Gs = A["runde"], A["G_stern"]
    G = {a: A["G"][:, j] for j, a in enumerate(STUFEN)}
    zl = ["# Ridge-Pipeline, Stufe B5: Familien schrittweise zum Kern (vierte Stichprobe)", "",
          f"Lauf `{ordner.name}`, {meta['rechner']}, {len(rd)} Zustände, unbenutzt in Schritt 1 und B2–B4. Dauer "
          f"{meta.get('zeit_s', 0) / 60:.0f} min. Verfahren und Regel im Kopf von `netz_sslp/ridge_b5.py`.", "",
          "| Stufe | Merkmale | σ alle | Lernfehler ≥ 4 | " + " | ".join(f"ΣG/ΣG* {rn}" for rn, _, _ in RUNDEN)
          + " | MILPs ≥ 4 |", "|---|--:|--:|--:|" + "--:|" * len(RUNDEN) + "--:|"]
    for j, a in enumerate(STUFEN):
        i = meta["modelle"][a]
        zl.append(f"| {a} | {i['spalten']} | {i['sigma']['alle']:.3f} | {i['lern4']:.3f} | " + " | ".join(
            f"{G[a][(rd >= lo) & (rd <= hi)].sum() / Gs[(rd >= lo) & (rd <= hi)].sum():.3f}" for _, lo, hi in RUNDEN)
            + f" | {A['milps'][rd >= 4, j].mean():.2f} |")
    rng = np.random.default_rng(20261214)
    w4 = rd >= 4
    zl += ["", "## Schritte (ΣG alle Runden; 90-%-Cluster-Bootstrap über Instanzen)", "",
           "| Schritt | Änderung ΣG | 90-%-Intervall | Runde ≥ 4 | gegen Kern | Verbesserung |", "|---|--:|--:|--:|--:|---|"]
    wahl, weiter = STUFEN[0], True
    for alt, neu in zip(STUFEN, STUFEN[1:]):
        rel, lo, hi = _boot(G[alt], G[neu], inst, rng)
        besser = G[neu].sum() > G[alt].sum()
        zl.append(f"| {alt} → {neu} | {rel:+.2%} | [{lo:+.1%}; {hi:+.1%}] | "
                  f"{G[neu][w4].sum() / G[alt][w4].sum() - 1:+.1%} | {G[neu].sum() / G['kern'].sum() - 1:+.1%} | "
                  f"{'ja' if besser else 'nein'} |")
        if weiter and besser:
            wahl = neu
        else:
            weiter = False
    zl += ["", f"**Gewählte Stufe: {wahl}.**", "", "Prüfung: Master-Wiederaufbau größte relative Abweichung "
           f"{np.max(np.abs(A['lb0'] - A['lb0_gesp']) / np.maximum(np.abs(A['lb0_gesp']), 1.0)):.1e}."]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


def alle(parallel: int, teile: int) -> None:
    from netz_sslp.ridge_af2_kombi import modelle
    mk = json.loads((SSLP / KOMBI / "meta.json").read_text(encoding="utf-8"))
    ma = json.loads((SSLP / AF2 / "meta.json").read_text(encoding="utf-8"))
    m3 = json.loads((SSLP / B3 / "meta.json").read_text(encoding="utf-8"))
    ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}"
    ordner.mkdir(parents=True)
    (ordner / "stichprobe_frisch.json").write_text(json.dumps(vierte_stichprobe(), indent=1), encoding="utf-8")
    hier = str(ordner.relative_to(SSLP))
    quellen = {"kern": [KOMBI, "kern"], "E7": [AF2, "kern_E7"], "E37": [hier, "kern_E37"], "E367": [hier, "kern_E367"],
               "E3467": [B3, "kern_E3467"]}
    meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), lauf1=LAUF1, lauf_af2=AF2,
                instanzen=mk["instanzen"], je=None, arme=STUFEN, quellen=quellen,
                rechner=f"{platform.node()} ({platform.platform()})")
    sichern = lambda: (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    sichern()
    t0 = time.time()
    info = {"kern": mk["modelle"]["kern"], "E7": ma["modelle"]["kern_E7"], "E3467": m3["modelle"]["E3467"]}
    for fam in ("37", "367"):
        info.update({k[5:]: v for k, v in modelle(ordner, dict(meta, familien=fam, ziele=[f"kern_E{fam}"])).items()})
    meta["modelle"] = info
    sichern()
    meta["fehler"] = _pool(ordner, [(f"b5_{n}_t{t}", ["bewerten", str(ordner), n, str(t), str(teile)])
                                    for t in range(teile) for n in meta["instanzen"]], parallel,
                           modul="netz_sslp.ridge_b2")
    meta["zeit_s"] = time.time() - t0
    sichern()
    bericht(ordner)
    print(f"Lauf fertig: {ordner}" + (f" (Fehlschläge: {meta['fehler']})" if meta["fehler"] else ""), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "bericht"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--teile", type=int, default=2)
    a = ap.parse_args()
    if a.modus == "alle":
        alle(a.parallel, a.teile)
    else:
        bericht(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
