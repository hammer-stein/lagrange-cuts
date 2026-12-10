"""Ridge-Pipeline, Stufe A.F2, Kombination: Kern A–D plus mehrere neue Familien zugleich gegen den Kern allein
(RIDGE_PLAN.md 3b; SSLP, Gurobi 10, 10.12.2026).

Nutzerauftrag 10.12.: Kern + E1, E3, E4, E6, E7 gegen Kern. Merkmale E aus dem A.F2-Lauf (`ridge_af2/<lauf>/merkmale_e`,
nicht neu berechnet). Sonst wie A.F2 (`ridge_af2.py`): Ziel λ_c, Ridge quadratisch, 3 Faltungen über Instanzen, α innen;
σ je Runde und Lernfehler Runde ≥ 4 auf allen Trainingszuständen, Mastergewinn G des Cuts an der Vorhersage auf der
500er-Stichprobe (`ridge_zv.bewerten`), beide Modelle im selben Lauf.

Regel wie A.F2: signifikant, wenn ΣG gegen den Kern ≥ +1 % und 90-%-Cluster-Bootstrap über Instanzen ganz über 0.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_af2_kombi alle netz_sslp/ridge_af2/<lauf> [--familien 13467] [--parallel 8] [--je N]
  python -m netz_sslp.ridge_af2_kombi bericht netz_sslp/ridge_af2/<ordner>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import time
from pathlib import Path

import numpy as np

from netz_sslp.ridge_af2 import ZIEL, _e_laden
from netz_sslp.ridge_daten import _speichern
from netz_sslp.ridge_zv import RUNDEN, _boot, _pool, daten

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_af2"
SCHWELLE = 0.01


def modelle(ordner: Path, meta: dict) -> dict:
    from netz_sslp.ridge import FALTEN, anpassen, faltung, form
    from netz_sslp.ridge_merkmale import NAMEN
    from netz_sslp.ridge_merkmale_e import E_FAMILIE
    zl = daten(meta)
    E = _e_laden(SSLP / meta["lauf_af2"])
    for z in zl:
        z["X"] = np.column_stack([z["X"], E[(z["name"], z["i"])]])
    F0 = len(NAMEN)
    rd = np.array([z["runde"] for z in zl])
    mm = np.array([len(z[ZIEL]) for z in zl])
    info = {}
    for k in meta["ziele"]:
        t0 = time.time()
        fam = list(meta["familien"]) if k != "kern" else []
        sp = np.concatenate([np.arange(F0), F0 + np.flatnonzero(np.isin(E_FAMILIE, fam))]).astype(int)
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


def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    mod, kz = meta.get("modelle", {}), meta["ziele"]
    zl = [f"# Ridge-Pipeline, Stufe A.F2, Kombination: Kern + E{','.join(meta['familien'])} gegen Kern (Ziel λ_c)", "",
          f"Lauf `{ordner.name}`, {meta.get('rechner', '?')}, Merkmale E aus `{meta['lauf_af2']}`"
          + (f" (Probe, je {meta['je']})" if meta.get("je") else "")
          + f". Dauer {meta.get('zeit_s', float('nan')) / 60:.0f} min. Verfahren im Kopf von "
          "`netz_sslp/ridge_af2_kombi.py`.", "", "## σ zum Label λ_c und Lernfehler", "",
          "| Modell | Merkmale | " + " | ".join(f"σ Runde {rn}" for rn, _, _ in RUNDEN) + " | Lernfehler ≥ 4 |",
          "|---|--:|" + "--:|" * len(RUNDEN) + "--:|"]
    for k in kz:
        i = mod.get(k, {})
        zl.append(f"| {k} | {i.get('spalten', '')} | " + " | ".join(
            f"{i.get('sigma', {}).get(rn, float('nan')):.3f}" for rn, _, _ in RUNDEN) + f" | {i.get('lern4', float('nan')):.3f} |")
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    if R:
        A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
        inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
        rd, Gs = A["runde"], A["G_stern"]
        G = {k: A["G"][:, j] for j, k in enumerate(kz)}
        zl += ["", f"## Mastergewinn des Cuts an der Vorhersage ({len(rd)} Zustände), ΣG/ΣG*", "",
               "| Modell | " + " | ".join(f"Runde {rn}" for rn, _, _ in RUNDEN) + " |", "|---|" + "--:|" * len(RUNDEN)]
        for k in kz:
            zl.append(f"| {k} | " + " | ".join(
                f"{np.sum(G[k][(rd >= lo) & (rd <= hi)]) / np.sum(Gs[(rd >= lo) & (rd <= hi)]):.3f}"
                if ((rd >= lo) & (rd <= hi)).any() else "–" for rn, lo, hi in RUNDEN) + " |")
        rng = np.random.default_rng(20261210)
        neu = kz[1]
        rel, lo, hi = _boot(G["kern"], G[neu], inst, rng)
        w4 = rd >= 4
        rel4 = G[neu][w4].sum() / G["kern"][w4].sum() - 1 if w4.any() else float("nan")
        ok = rel >= SCHWELLE and lo > 0
        zl += ["", "## Vergleich gegen den Kern", "",
               f"ΣG {rel:+.1%} [{lo:+.1%}; {hi:+.1%}] (90-%-Cluster-Bootstrap über Instanzen), Runde ≥ 4 {rel4:+.1%}; "
               f"einzeln besser / schlechter {int(np.sum(G[neu] > G['kern'] * (1 + 1e-9) + 1e-12))} / "
               f"{int(np.sum(G[neu] < G['kern'] * (1 - 1e-9) - 1e-12))}.", "",
               f"**{'Signifikante Verbesserung' if ok else 'Keine signifikante Verbesserung'} gegenüber dem Kern** "
               f"(Regel: ΣG ≥ +{SCHWELLE:.0%} und Intervall ganz über 0)."]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


def alle(lauf_af2: Path, familien: str, parallel: int, je: int | None, label: str | None) -> None:
    lauf_af2 = lauf_af2.resolve()
    m2 = json.loads((lauf_af2 / "meta.json").read_text(encoding="utf-8"))
    ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}_kombi_E{familien}{'_' + label if label else ''}"
    ordner.mkdir(parents=True)
    meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), lauf1=m2["lauf1"],
                lauf_af2=str(lauf_af2.relative_to(SSLP)), instanzen=m2["instanzen"], je=je, familien=familien,
                ziel=ZIEL, ziele=["kern", f"kern_E{familien}"], rechner=f"{platform.node()} ({platform.platform()})")
    sichern = lambda: (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    sichern()
    t0 = time.time()
    meta["modelle"] = modelle(ordner, meta)
    sichern()
    fehler = _pool(ordner, [(f"bewertung_{n}_t{t}", ["bewerten", str(ordner), n, str(t), "2"])
                            for t in range(2) for n in meta["instanzen"]], parallel)
    meta["zeit_s"] = time.time() - t0
    meta["fehler"] = fehler
    sichern()
    bericht(ordner)
    print(f"Lauf fertig: {ordner}" + (f" (Fehlschläge: {fehler})" if fehler else ""), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "bericht"])
    ap.add_argument("ordner", type=Path)
    ap.add_argument("--familien", default="13467")
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--je", type=int, default=None)
    ap.add_argument("--label", default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        alle(a.ordner, a.familien, a.parallel, a.je, a.label)
    else:
        bericht(a.ordner.resolve())


if __name__ == "__main__":
    main()
