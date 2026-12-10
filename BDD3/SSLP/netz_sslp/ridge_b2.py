"""Ridge-Pipeline, Stufe B2: Z3 um drei Ridge-Vorhersagen auf frischer Stichprobe (RIDGE_PLAN.md; Mac, 10.12.2026).

Anlass: A.F2-Kombination (`ridge_af2/<kombi>`) wählte Kern + E1, E3, E4, E6, E7 nach Punktschätzern auf derselben
500er-Stichprobe, auf der auch bewertet wurde (Auswahlverzerrung); E3 kostet online 2m LPs je Separation.

Frische Stichprobe: aus den übrigen Trainingszuständen (λ*, λ_c und Merkmale vorhanden), ohne jeden Zustand der alten
Stichprobe, gleich viele je Instanz wie dort, Seed 20261211. Die Vorhersagen sind außerhalb der Stichprobe im Sinne der
Instanz-Faltungen (Modell nie auf der Instanz des Zustands gelernt); die Familienwahl kannte diese Zustände nicht.

Arme (Z3 wie in `ridge_b.py`: frische Kopie der Historie, RstrMIP-Basis K = 10, KonfigCL(early=True), 600 s):
- **kern:** A–D (A.F); **E13467:** Kern + E1, E3, E4, E6, E7 (Vorhersagen aus dem Kombi-Lauf);
- **E1467:** Kern + E1, E4, E6, E7, ohne E3 (hier neu angepasst, gleiches Verfahren wie `ridge_af2_kombi.modelle`).
Maß: Mastergewinn G des eingefügten Cuts relativ zu G* (Cut an λ*), dazu q = h/h* und MILPs.

Vorab-Regel (von Claude gesetzt 10.12., Form wie A.F2): (1) Bestätigung: E13467 gegen kern ΣG ≥ +1 % und
90-%-Cluster-Bootstrap über Instanzen ganz über 0. (2) E3 bleibt nur, wenn E13467 gegen E1467 ebenso ≥ +1 % mit
Intervall ganz über 0; sonst gilt E1467 (bzw. kern, falls auch E1467 gegen kern die Schwelle verfehlt).

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_b2 alle <lauf_kombi> [--parallel 8] [--teile 2] [--je N] [--label L]
  python -m netz_sslp.ridge_b2 bericht netz_sslp/ridge_b2/<ordner>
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
from netz_sslp.ridge_zv import RUNDEN, _boot, _pool, _vorhersage

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_b2"
ARME = ["kern", "E13467", "E1467"]
LIMIT, SCHWELLE = 600.0, 0.01


def frische_stichprobe(lauf1: Path, je: int | None) -> dict[str, list[int]]:
    alt = json.loads((lauf1 / "stichprobe.json").read_text(encoding="utf-8"))
    aus = {}
    for n, (name, ids) in enumerate(sorted(alt.items())):
        _, idx, _, _ = zustaende(name, None)
        frei = np.setdiff1d(idx, ids)
        anz = min(3 if je else len(ids), len(frei))
        aus[name] = sorted(int(v) for v in np.random.default_rng([20261211, n]).choice(frei, anz, replace=False))
    return aus


def _quellen(meta: dict) -> dict[str, tuple[Path, str]]:
    if "quellen" in meta:                                   # Stufe B3 (ridge_b3.py): Arm → (Laufordner, Modell)
        return {a: (SSLP / o, z) for a, (o, z) in meta["quellen"].items()}
    k = SSLP / meta["lauf_kombi"]
    return {"kern": (k, "kern"), "E13467": (k, "kern_E13467"), "E1467": (Path(meta["ordner"]), "kern_E1467")}


def bewerten(ordner: Path, name: str, teil: int, teile: int) -> None:
    from sslp_wirte.cl import KonfigCL
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.n_eps import MasterInkr, ZustandN
    from netz_sslp.zentriert import zentrierte_separation
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    b, idx, lam_s, h_s = zustaende(name, None)
    pos = {int(i): k for k, i in enumerate(idx)}
    st = json.loads((ordner / "stichprobe_frisch.json").read_text(encoding="utf-8"))[name]
    g = np.linspace(0, len(st), teile + 1).round().astype(int)
    ids = st[g[teil]:g[teil + 1]]
    vor = {a: _vorhersage(o, z, name) for a, (o, z) in _quellen(meta).items()}
    inst, env = instanz(name), umgebung(1)
    mi, k_cl = MasterInkr(inst, b, env), KonfigCL(early=True)
    arme = meta.get("arme", ARME)
    n, A = len(ids), len(arme)
    E = dict(idx=np.array(ids), runde=b["runde"][ids], G_stern=np.full(n, np.nan), lb0=np.full(n, np.nan),
             lb0_gesp=np.full(n, np.nan), G=np.full((n, A), np.nan), q=np.full((n, A), np.nan),
             milps=np.full((n, A), np.nan), zeit=np.full((n, A), np.nan))
    for a, i in enumerate(ids):
        k, s = pos[i], int(b["s"][i])
        x, th = np.asarray(b["x"][i], float), float(b["theta"][i])
        liste = b["steig_daten"][b["steig_s"] == s][: int(b["n_steig"][i])]
        hist = [list(map(float, r)) for r in b["hist_daten"][b["hist_s"] == s][: int(b["n_hist"][i])]]
        basis = [np.asarray(liste[int(t)], float) for t in b["basis_idx"][i, : int(b["n_basis"][i])]]
        z = SimpleNamespace(inst=inst, env=env, szen={s: Szenario(inst, s, env)}, n_unter=0)
        E["lb0"][a] = mi.bis(int(b["n_master"][i]))
        E["lb0_gesp"][a] = float(b["master_wert"][i])
        E["G_stern"][a] = mi.gewinn(s, lam_s[k], ZustandN(z.szen[s], b, i, h_s[k], EPS).q_von(lam_s[k]))[0]
        for ja, arm in enumerate(arme):
            t0 = time.time()
            e = zentrierte_separation(z, s, basis, vor[arm][i], [list(r) for r in hist], x.tolist(), th, k_cl,
                                      lambda: max(LIMIT - (time.time() - t0), 0.0), dict(cut_lp=0.0, unter=0.0), "Z3")
            E["zeit"][a, ja], E["milps"][a, ja] = time.time() - t0, e["schritte"]
            if e["cut"]:
                lam, qc = -np.asarray(e["pi"], float) / e["pi0"], float(e["L"]) / e["pi0"]
                E["q"][a, ja] = (qc + float(lam @ x) - th) / h_s[k]
                E["G"][a, ja] = mi.gewinn(s, lam, qc)[0]
            else:
                E["q"][a, ja] = E["G"][a, ja] = 0.0
    (ordner / "bewertung").mkdir(exist_ok=True)
    _speichern(ordner / "bewertung" / f"{name}_t{teil}.npz", **E)


def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
    inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
    rd, Gs = A["runde"], A["G_stern"]
    G = {a: A["G"][:, j] for j, a in enumerate(ARME)}
    zl = ["# Ridge-Pipeline, Stufe B2: Z3 um drei Vorhersagen, frische Stichprobe", "",
          f"Lauf `{ordner.name}`, {meta['rechner']}, Vorhersagen aus `{meta['lauf_kombi']}` (kern, E13467) und diesem "
          f"Lauf (E1467). {len(rd)} frische Zustände auf {len(np.unique(inst))} Instanzen. Dauer "
          f"{meta.get('zeit_s', 0) / 60:.0f} min. Verfahren und Vorab-Regel im Kopf von `netz_sslp/ridge_b2.py`.", "",
          "| Arm | Runde | n | ΣG/ΣG* | G = 0 | q Median | MILPs Mittel | Zeit Mittel (s) |",
          "|---|---|--:|--:|--:|--:|--:|--:|"]
    for j, a in enumerate(ARME):
        for rn, lo, hi in RUNDEN:
            w = (rd >= lo) & (rd <= hi)
            if w.any():
                zl.append(f"| {a} | {rn} | {w.sum()} | {G[a][w].sum() / Gs[w].sum():.3f} | "
                          f"{np.mean(G[a][w] <= 1e-9 * np.maximum(Gs[w], 1)):.2f} | {np.median(A['q'][w, j]):.2f} | "
                          f"{A['milps'][w, j].mean():.2f} | {A['zeit'][w, j].mean():.2f} |")
    rng = np.random.default_rng(20261211)
    zl += ["", "## Vergleiche (ΣG, alle Runden; 90-%-Cluster-Bootstrap über Instanzen)", "",
           "| Vergleich | Änderung ΣG | 90-%-Intervall | ΣG Runde ≥ 4 | erfüllt (≥ +1 %, Intervall > 0) |",
           "|---|--:|--:|--:|---|"]
    ok = {}
    w4 = rd >= 4
    for neu, alt in (("E13467", "kern"), ("E1467", "kern"), ("E13467", "E1467")):
        rel, lo, hi = _boot(G[alt], G[neu], inst, rng)
        ok[(neu, alt)] = rel >= SCHWELLE and lo > 0
        r4 = G[neu][w4].sum() / G[alt][w4].sum() - 1 if w4.any() else float("nan")
        zl.append(f"| {neu} gegen {alt} | {rel:+.1%} | [{lo:+.1%}; {hi:+.1%}] | {r4:+.1%} | "
                  f"{'ja' if ok[(neu, alt)] else 'nein'} |")
    if ok[("E13467", "E1467")] and ok[("E13467", "kern")]:
        wahl = "E13467 (E3 bleibt)"
    elif ok[("E1467", "kern")]:
        wahl = "E1467 (E3 fällt weg)"
    else:
        wahl = "kern (Kombination auf frischer Stichprobe nicht bestätigt)"
    lb = np.max(np.abs(A["lb0"] - A["lb0_gesp"]) / np.maximum(np.abs(A["lb0_gesp"]), 1.0))
    zl += ["", f"**Vorab-Regel: {wahl}.**", "", f"Prüfung: Master-Wiederaufbau größte relative Abweichung {lb:.1e}."]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


def alle(lauf_kombi: Path, parallel: int, teile: int, je: int | None, label: str | None) -> None:
    from netz_sslp.ridge_af2_kombi import modelle
    lauf_kombi = lauf_kombi.resolve()
    mk = json.loads((lauf_kombi / "meta.json").read_text(encoding="utf-8"))
    ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
    ordner.mkdir(parents=True)
    meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), lauf1=mk["lauf1"], lauf_af2=mk["lauf_af2"],
                lauf_kombi=str(lauf_kombi.relative_to(SSLP)), ordner=str(ordner), instanzen=mk["instanzen"],
                je=None, familien="1467", ziele=["kern_E1467"], rechner=f"{platform.node()} ({platform.platform()})")
    sichern = lambda: (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    st = frische_stichprobe(SSLP / mk["lauf1"], je)
    (ordner / "stichprobe_frisch.json").write_text(json.dumps(st, indent=1), encoding="utf-8")
    sichern()
    t0 = time.time()
    meta["modelle"] = modelle(ordner, meta)          # nur kern_E1467; Faltungen auf allen Trainingszuständen
    sichern()
    meta["fehler"] = _pool(ordner, [(f"b2_{n}_t{t}", ["bewerten", str(ordner), n, str(t), str(teile)])
                                    for t in range(teile) for n in meta["instanzen"]], parallel,
                           modul="netz_sslp.ridge_b2")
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
        alle(Path(a.rest[0]), a.parallel, a.teile, a.je, a.label)
    elif a.modus == "bewerten":
        bewerten(Path(a.rest[0]), a.rest[1], int(a.rest[2]), int(a.rest[3]))
    else:
        bericht(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
