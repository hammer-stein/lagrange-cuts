"""Diagnosen: Warum trägt die Ridge-Vorhersage spät weniger? (Mac, 10.12.2026; Ziel λ_c, volles Modell CABD_quad)

D1 Tor je Runde: Z3 um λ* gestört mit σ ∈ {0,05; 0,1; 0,2} (wie ridge_b, gleiche Ziehung z je Zustand) und Z3 um λ̂_c
   auf der Bewertungsstichprobe (500); ΣG/ΣG* je Rundengruppe → welcher Fehler ist spät noch tragbar?
D2 Getrennte Ridge nur für Runde ≥ 4 gegen das gemeinsame Modell (σ zum Label auf Runde ≥ 4, außerhalb der Stichprobe).
D3 Lernfehler (auf den Lerninstanzen) gegen Testfehler (außerhalb) je Runde für das gemeinsame Modell.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_diag alle <lauf1> <lauf_zv> [--parallel 8] [--teile 2] [--je N] [--label L]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import time
import zlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from netz_sslp.ridge_daten import EPS, _speichern, zustaende
from netz_sslp.ridge_zv import RUNDEN, _pool, _vorhersage, daten

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_diag"
SIGMAS = (0.05, 0.1, 0.2)
ARME = ["Z3_c"] + [f"Z3_s{s:g}" for s in SIGMAS]
LIMIT = 600.0


# ---------------------------------------------------------------- D2, D3 (reine Regression)
def regression(meta: dict) -> list[str]:
    from netz_sslp.ridge import FALTEN, anpassen, faltung, form
    from netz_sslp.ridge_merkmale import familien_spalten
    zl = daten(meta)
    sp = familien_spalten("CABD")

    def sig(paare):
        d = np.concatenate([u - y for u, y in paare]) if paare else np.array([np.nan])
        return float(np.sqrt(np.mean(d ** 2)))

    def gruppe(z, lo, hi):
        return lo <= z["runde"] <= hi
    test, lern, spaet = {}, {}, {}
    for f in FALTEN:
        L = [z for z in zl if faltung(z["name"]) != f]
        T = [z for z in zl if faltung(z["name"]) == f]
        r, _ = anpassen(L, sp, "quad", "c")
        for z in T:
            test[id(z)] = r(form(z["X"][:, sp], "quad"))
        for z in L:
            lern.setdefault(id(z), []).append(r(form(z["X"][:, sp], "quad")))
        L4 = [z for z in L if z["runde"] >= 4]
        r4, _ = anpassen(L4, sp, "quad", "c")
        for z in T:
            if z["runde"] >= 4:
                spaet[id(z)] = r4(form(z["X"][:, sp], "quad"))
    out = ["## D3 Lernfehler gegen Testfehler (σ zum Label λ_c, gemeinsames Modell)", "",
           "| Runde | Zustände | Lernfehler | Testfehler | Verhältnis |", "|---|--:|--:|--:|--:|"]
    for rn, lo, hi in RUNDEN:
        g = [z for z in zl if gruppe(z, lo, hi)]
        if not g:
            continue
        sl = sig([(u, z["c"]) for z in g for u in lern[id(z)]])
        st = sig([(test[id(z)], z["c"]) for z in g])
        out.append(f"| {rn} | {len(g)} | {sl:.3f} | {st:.3f} | {st / sl:.2f} |")
    g4 = [z for z in zl if z["runde"] >= 4]
    out += ["", "## D2 Getrennte Ridge für Runde ≥ 4", "",
            f"Runde ≥ 4 ({len(g4)} Zustände), σ zum Label außerhalb der Stichprobe: gemeinsames Modell "
            f"{sig([(test[id(z)], z['c']) for z in g4]):.3f}, nur auf Runde ≥ 4 gelernt "
            f"{sig([(spaet[id(z)], z['c']) for z in g4]):.3f}."]
    return out


# ---------------------------------------------------------------- D1 (MILPs)
def bewerten(ordner: Path, name: str, teil: int, teile: int) -> None:
    from sslp_wirte.cl import KonfigCL
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.n_eps import MasterInkr, ZustandN
    from netz_sslp.orakel_online import stoeren
    from netz_sslp.zentriert import zentrierte_separation
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    b, idx, lam_s, h_s = zustaende(name, None)
    pos = {int(i): k for k, i in enumerate(idx)}
    st = json.loads((SSLP / meta["lauf1"] / "stichprobe.json").read_text(encoding="utf-8"))[name]
    st = st[:3] if meta.get("je") else st
    g = np.linspace(0, len(st), teile + 1).round().astype(int)
    ids = st[g[teil]:g[teil + 1]]
    vor = _vorhersage(SSLP / meta["lauf_zv"], "c", name)
    inst, env = instanz(name), umgebung(1)
    mi, k_cl = MasterInkr(inst, b, env), KonfigCL(early=True)
    n, A = len(ids), len(ARME)
    E = dict(idx=np.array(ids), runde=b["runde"][ids], G_stern=np.full(n, np.nan), G=np.full((n, A), np.nan),
             milps=np.full((n, A), np.nan))
    for a, i in enumerate(ids):
        k, s = pos[i], int(b["s"][i])
        x, th = np.asarray(b["x"][i], float), float(b["theta"][i])
        liste = b["steig_daten"][b["steig_s"] == s][: int(b["n_steig"][i])]
        hist = [list(map(float, r)) for r in b["hist_daten"][b["hist_s"] == s][: int(b["n_hist"][i])]]
        basis = [np.asarray(liste[int(t)], float) for t in b["basis_idx"][i, : int(b["n_basis"][i])]]
        z = SimpleNamespace(inst=inst, env=env, szen={s: Szenario(inst, s, env)}, n_unter=0)
        zn = np.random.default_rng([zlib.crc32(name.encode()), i]).standard_normal(inst.m)
        mi.bis(int(b["n_master"][i]))
        E["G_stern"][a] = mi.gewinn(s, lam_s[k], ZustandN(z.szen[s], b, i, h_s[k], EPS).q_von(lam_s[k]))[0]
        zentren = [vor[i]] + [stoeren(lam_s[k], sg, th, zn) for sg in SIGMAS]
        for ja, c in enumerate(zentren):
            t0 = time.time()
            e = zentrierte_separation(z, s, basis, c, [list(r) for r in hist], x.tolist(), th, k_cl,
                                      lambda: max(LIMIT - (time.time() - t0), 0.0), dict(cut_lp=0.0, unter=0.0), "Z3")
            E["milps"][a, ja] = e["schritte"]
            E["G"][a, ja] = mi.gewinn(s, -np.asarray(e["pi"], float) / e["pi0"], float(e["L"]) / e["pi0"])[0] \
                if e["cut"] else 0.0
    (ordner / "bewertung").mkdir(exist_ok=True)
    _speichern(ordner / "bewertung" / f"{name}_t{teil}.npz", **E)


def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    R = [np.load(f) for f in sorted((ordner / "bewertung").glob("*.npz")) if ".tmp" not in f.name]
    A = {k: np.concatenate([r[k] for r in R]) for k in R[0].files}
    rd, Gs = A["runde"], A["G_stern"]
    zl = ["# Diagnosen: Ridge früh gegen spät (Ziel λ_c, volles Modell)", "",
          f"Lauf `{ordner.name}`, {meta['rechner']}, Dauer {meta.get('zeit_s', 0) / 60:.0f} min. Verfahren im Kopf von "
          "`netz_sslp/ridge_diag.py`.", "", "## D1 Tor je Runde: ΣG/ΣG* von Z3 (MILPs Mittel)", "",
          "| Runde | n | " + " | ".join(ARME) + " |", "|---|--:|" + "--:|" * len(ARME)]
    for rn, lo, hi in RUNDEN:
        w = (rd >= lo) & (rd <= hi)
        if w.any():
            zl.append(f"| {rn} | {w.sum()} | " + " | ".join(
                f"{A['G'][w, j].sum() / Gs[w].sum():.3f} ({A['milps'][w, j].mean():.1f})" for j in range(len(ARME))) + " |")
    zl += [""] + meta.get("regression", [])
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


def alle(lauf1: Path, lauf_zv: Path, parallel: int, teile: int, je: int | None, label: str | None) -> None:
    m1 = json.loads((lauf1.resolve() / "meta.json").read_text(encoding="utf-8"))
    ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
    ordner.mkdir(parents=True)
    meta = dict(lauf1=str(lauf1.resolve().relative_to(SSLP)), lauf_zv=str(lauf_zv.resolve().relative_to(SSLP)),
                instanzen=m1["instanzen"], je=je, teile=teile, rechner=f"{platform.node()} ({platform.platform()})")
    sichern = lambda: (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    sichern()
    t0 = time.time()
    meta["regression"] = regression(meta)
    sichern()
    print("\n".join(meta["regression"]), flush=True)
    meta["fehler"] = _pool(ordner, [(f"d1_{n}_t{t}", ["bewerten", str(ordner), n, str(t), str(teile)])
                                    for t in range(teile) for n in meta["instanzen"]], parallel,
                           modul="netz_sslp.ridge_diag")
    meta["zeit_s"] = time.time() - t0
    sichern()
    bericht(ordner)
    print(f"Lauf fertig: {ordner}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "bewerten", "bericht"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--teile", type=int, default=2)
    ap.add_argument("--je", type=int, default=None)
    ap.add_argument("--label", default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        alle(Path(a.rest[0]), Path(a.rest[1]), a.parallel, a.teile, a.je, a.label)
    elif a.modus == "bewerten":
        bewerten(Path(a.rest[0]), a.rest[1], int(a.rest[2]), int(a.rest[3]))
    else:
        bericht(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
