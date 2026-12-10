"""Ridge-Pipeline, Stufe B4: Kern + E3 gegen Kern + E3467 auf einer dritten, unbenutzten Stichprobe
(RIDGE_PLAN.md; Mac, 10.12.2026, Nutzerauftrag).

Anlass: B3 (`ridge_b3/<lauf>`) – E1 schadet, E4/E6/E7 einzeln nicht nachweisbar, können sich aber gegenseitig
ersetzen. Dritte Stichprobe: aus den Trainingszuständen ohne die alte (Schritt 1) und die frische (B2/B3), je Instanz
gleich viele wie dort, Seed 20261212. Modelle wie `ridge_af2_kombi.modelle` (Ziel λ_c, quadratisch, 3 Faltungen über
Instanzen); E3467 aus B3, E3 hier angepasst. Bewertung wie B2 (`ridge_b2.bewerten`: Z3 um die Vorhersage, G, q, MILPs).
Keine Vorab-Regel; beschreibend.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_b4 alle <lauf_b3> [--parallel 8] [--teile 2]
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
AUS = SSLP / "netz_sslp" / "ridge_b4"


def dritte_stichprobe(lauf1: Path, lauf_b3: Path) -> dict[str, list[int]]:
    alt = json.loads((lauf1 / "stichprobe.json").read_text(encoding="utf-8"))
    frisch = json.loads((lauf_b3 / "stichprobe_frisch.json").read_text(encoding="utf-8"))
    aus = {}
    for n, name in enumerate(sorted(alt)):
        _, idx, _, _ = zustaende(name, None)
        frei = np.setdiff1d(idx, alt[name] + frisch[name])
        aus[name] = sorted(int(v) for v in np.random.default_rng([20261212, n]).choice(frei, len(alt[name]), replace=False))
    return aus


def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    arme = meta["arme"]
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
    inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
    rd, Gs = A["runde"], A["G_stern"]
    G = {a: A["G"][:, j] for j, a in enumerate(arme)}
    zl = ["# Ridge-Pipeline, Stufe B4: Kern + E3 gegen Kern + E3467 (dritte Stichprobe)", "",
          f"Lauf `{ordner.name}`, {meta['rechner']}, {len(rd)} Zustände, unbenutzt in Schritt 1, B2 und B3. Dauer "
          f"{meta.get('zeit_s', 0) / 60:.0f} min. Verfahren im Kopf von `netz_sslp/ridge_b4.py`; keine Vorab-Regel.", "",
          "| Arm | Merkmale | σ alle | σ ≥ 4 | Lernfehler ≥ 4 | " + " | ".join(f"ΣG/ΣG* {rn}" for rn, _, _ in RUNDEN)
          + " | MILPs ≥ 4 |", "|---|--:|--:|--:|--:|" + "--:|" * len(RUNDEN) + "--:|"]
    for j, a in enumerate(arme):
        i = meta["modelle"][a]
        zl.append(f"| {a} | {i['spalten']} | {i['sigma']['alle']:.3f} | {i['sigma'].get('≥ 4', float('nan')):.3f} | "
                  f"{i['lern4']:.3f} | " + " | ".join(
                      f"{G[a][(rd >= lo) & (rd <= hi)].sum() / Gs[(rd >= lo) & (rd <= hi)].sum():.3f}" for _, lo, hi in RUNDEN)
                  + f" | {A['milps'][rd >= 4, j].mean():.2f} |")
    rel, lo, hi = _boot(G["E3"], G["E3467"], inst, np.random.default_rng(20261213))
    w4 = rd >= 4
    zl += ["", f"E3467 gegen E3: ΣG {rel:+.1%} [{lo:+.1%}; {hi:+.1%}] (90-%-Cluster-Bootstrap über Instanzen), "
           f"Runde ≥ 4 {G['E3467'][w4].sum() / G['E3'][w4].sum() - 1:+.1%}, einzeln besser / schlechter "
           f"{int(np.sum(G['E3467'] > G['E3'] * (1 + 1e-9) + 1e-12))} / "
           f"{int(np.sum(G['E3467'] < G['E3'] * (1 - 1e-9) - 1e-12))}.", "",
           f"Prüfung: Master-Wiederaufbau größte relative Abweichung "
           f"{np.max(np.abs(A['lb0'] - A['lb0_gesp']) / np.maximum(np.abs(A['lb0_gesp']), 1.0)):.1e}."]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


def alle(lauf_b3: Path, parallel: int, teile: int) -> None:
    from netz_sslp.ridge_af2_kombi import modelle
    lauf_b3 = lauf_b3.resolve()
    m3 = json.loads((lauf_b3 / "meta.json").read_text(encoding="utf-8"))
    ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}"
    ordner.mkdir(parents=True)
    st = dritte_stichprobe(SSLP / m3["lauf1"], lauf_b3)
    (ordner / "stichprobe_frisch.json").write_text(json.dumps(st, indent=1), encoding="utf-8")
    quellen = {"E3": [str(ordner.relative_to(SSLP)), "kern_E3"], "E3467": m3["quellen"]["E3467"]}
    meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), lauf1=m3["lauf1"], lauf_af2=m3["lauf_af2"],
                lauf_b3=str(lauf_b3.relative_to(SSLP)), instanzen=m3["instanzen"], je=None, arme=list(quellen),
                quellen=quellen, rechner=f"{platform.node()} ({platform.platform()})")
    sichern = lambda: (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    sichern()
    t0 = time.time()
    info = {"E3467": m3["modelle"]["E3467"]}
    info.update({k[5:]: v for k, v in modelle(ordner, dict(meta, familien="3", ziele=["kern_E3"])).items()})
    meta["modelle"] = info
    sichern()
    meta["fehler"] = _pool(ordner, [(f"b4_{n}_t{t}", ["bewerten", str(ordner), n, str(t), str(teile)])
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
        alle(Path(a.rest[0]), a.parallel, a.teile)
    else:
        bericht(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
