"""Ridge-Pipeline, Stufe B3: Kern + E13467 gegen dieselbe Kombination mit je einer E-Familie weniger
(RIDGE_PLAN.md; Mac, 10.12.2026, Nutzerauftrag).

Weggelassen wird je einmal E1, E4, E6, E7 (E3 schon in B2: `ridge_b2/<lauf>`, E13467 gegen E1467). Modelle wie
`ridge_af2_kombi.modelle` (Ziel λ_c, Ridge quadratisch, 3 Faltungen über Instanzen, α innen, Merkmale E aus dem
A.F2-Lauf); E13467 aus dem Kombi-Lauf. Bewertung wie B2 (`ridge_b2.bewerten`: Z3 um die Vorhersage, Mastergewinn G,
q, MILPs) auf derselben frischen Stichprobe wie B2 (Kopie von `stichprobe_frisch.json`), also gepaart mit B2.

Keine Vorab-Regel (Nutzer 10.12.: Entscheidung nach Sichtung); der Bericht ist beschreibend.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_b3 alle <lauf_kombi> <lauf_b2> [--parallel 8] [--teile 2]
  python -m netz_sslp.ridge_b3 bericht netz_sslp/ridge_b3/<ordner>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import shutil
import time
from pathlib import Path

import numpy as np

from netz_sslp.ridge_zv import RUNDEN, _boot, _pool

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_b3"
VOLL = "13467"
OHNE = ("1", "4", "6", "7")


def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    arme = meta["arme"]
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
    inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
    rd, Gs = A["runde"], A["G_stern"]
    G = {a: A["G"][:, j] for j, a in enumerate(arme)}
    j = {a: k for k, a in enumerate(arme)}
    zl = ["# Ridge-Pipeline, Stufe B3: Kern + E13467 gegen je eine Familie weniger", "",
          f"Lauf `{ordner.name}`, {meta['rechner']}, {len(rd)} frische Zustände (wie `{meta['lauf_b2']}`). Dauer "
          f"{meta.get('zeit_s', 0) / 60:.0f} min. Verfahren im Kopf von `netz_sslp/ridge_b3.py`; keine Vorab-Regel.", "",
          "## Modelle (σ zum Label λ_c, alle Trainingszustände)", "",
          "| Modell | Merkmale | σ alle | σ ≥ 4 | Lernfehler ≥ 4 |", "|---|--:|--:|--:|--:|"]
    for a, i in meta["modelle"].items():
        zl.append(f"| {a} | {i['spalten']} | {i['sigma']['alle']:.3f} | {i['sigma'].get('≥ 4', float('nan')):.3f} | "
                  f"{i['lern4']:.3f} |")
    zl += ["", "## Z3 um die Vorhersage", "",
           "| Arm | " + " | ".join(f"ΣG/ΣG* {rn}" for rn, _, _ in RUNDEN) + " | MILPs ≥ 4 | Zeit ≥ 4 (s) |",
           "|---|" + "--:|" * len(RUNDEN) + "--:|--:|"]
    w4 = rd >= 4
    for a in arme:
        zl.append(f"| {a} | " + " | ".join(f"{G[a][(rd >= lo) & (rd <= hi)].sum() / Gs[(rd >= lo) & (rd <= hi)].sum():.3f}"
                                          for rn, lo, hi in RUNDEN) +
                  f" | {A['milps'][w4, j[a]].mean():.2f} | {A['zeit'][w4, j[a]].mean():.2f} |")
    rng = np.random.default_rng(20261212)
    zl += ["", f"## Beitrag jeder Familie: E{VOLL} gegen ohne sie (ΣG; 90-%-Cluster-Bootstrap über Instanzen)", "",
           "| ohne | Änderung ΣG durch die Familie | 90-%-Intervall | Runde ≥ 4 | Einzeln besser / schlechter | ΔMILPs ≥ 4 |",
           "|---|--:|--:|--:|--:|--:|"]
    v = f"E{VOLL}"
    for f in OHNE:
        o = f"E{VOLL.replace(f, '')}"
        rel, lo, hi = _boot(G[o], G[v], inst, rng)
        r4 = G[v][w4].sum() / G[o][w4].sum() - 1
        dm = A["milps"][w4, j[v]].mean() - A["milps"][w4, j[o]].mean()
        zl.append(f"| E{f} | {rel:+.1%} | [{lo:+.1%}; {hi:+.1%}] | {r4:+.1%} | "
                  f"{int(np.sum(G[v] > G[o] * (1 + 1e-9) + 1e-12))} / {int(np.sum(G[v] < G[o] * (1 - 1e-9) - 1e-12))} | "
                  f"{dm:+.2f} |")
    lb = np.max(np.abs(A["lb0"] - A["lb0_gesp"]) / np.maximum(np.abs(A["lb0_gesp"]), 1.0))
    zl += ["", f"E3 siehe B2 (`{meta['lauf_b2']}`): E13467 gegen E1467 +0,8 % [+0,4; +1,2], Runde ≥ 4 +2,3 %.", "",
           f"Prüfung: Master-Wiederaufbau größte relative Abweichung {lb:.1e}."]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


def alle(lauf_kombi: Path, lauf_b2: Path, parallel: int, teile: int) -> None:
    from netz_sslp.ridge_af2_kombi import modelle
    lauf_kombi, lauf_b2 = lauf_kombi.resolve(), lauf_b2.resolve()
    mk = json.loads((lauf_kombi / "meta.json").read_text(encoding="utf-8"))
    ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}"
    ordner.mkdir(parents=True)
    shutil.copy(lauf_b2 / "stichprobe_frisch.json", ordner / "stichprobe_frisch.json")
    rel = str(ordner.relative_to(SSLP))
    quellen = {f"E{VOLL}": [str(lauf_kombi.relative_to(SSLP)), f"kern_E{VOLL}"]}
    for f in OHNE:
        fam = VOLL.replace(f, "")
        quellen[f"E{fam}"] = [rel, f"kern_E{fam}"]
    meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), lauf1=mk["lauf1"], lauf_af2=mk["lauf_af2"],
                lauf_b2=str(lauf_b2.relative_to(SSLP)), instanzen=mk["instanzen"], je=None, arme=list(quellen),
                quellen=quellen, rechner=f"{platform.node()} ({platform.platform()})")
    sichern = lambda: (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    sichern()
    t0 = time.time()
    info = {f"E{VOLL}": mk["modelle"][f"kern_E{VOLL}"]}
    for f in OHNE:
        fam = VOLL.replace(f, "")
        info.update({k[5:]: v for k, v in modelle(ordner, dict(meta, familien=fam, ziele=[f"kern_E{fam}"])).items()})
    meta["modelle"] = info
    sichern()
    meta["fehler"] = _pool(ordner, [(f"b3_{n}_t{t}", ["bewerten", str(ordner), n, str(t), str(teile)])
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
        alle(Path(a.rest[0]), Path(a.rest[1]), a.parallel, a.teile)
    else:
        bericht(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
