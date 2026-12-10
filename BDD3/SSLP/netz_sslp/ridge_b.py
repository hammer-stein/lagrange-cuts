"""Ridge-Pipeline, Stufe B: zentrierte Suche Z3 um die Ridge-Vorhersage (RIDGE_PLAN.md; SSLP, Gurobi 10, 10.12.2026).

Zustände: die Bewertungsstichprobe aus Schritt 1 (500 Zustände der gen-Instanzen, `stichprobe.json`), Vorhersagen
außerhalb der Stichprobe aus dem A.ZV-Lauf (`ridge_zv/<lauf>/vorhersage/{c,p1}`; c = volles Modell CABD_quad, in A.F
gewählt, bitgleich). Je Zustand laufen mit frischer Kopie der Historie (inneres Modell, RstrMIP-Basis K = 10 wie im
Wirt erfasst, KonfigCL(early=True): δ = 0,5, α = 1, Restbudget 600 s) wie in `zentriert_offline.py`:
- **Z3_c:** Z3 um λ̂ des λ_c-Modells (Nutzerentscheid 10.12.);
- **Z3_p1:** Z3 um λ̂ des p1-Modells (Gewinner der A.ZV-Regel; zeigt, ob die Labelwahl in Z3 noch zählt);
- **Z3_s0.1, Z3_s0.3:** Z3 um λ* gestört wie im Online-Test (`orakel_online.stoeren`, gleiche Ziehung z je Zustand wie
  in `zentriert_offline.py`);
- **RLS:** RLS-Separation ohne Vorschlag (B10).
Bezug G* = Gewinn des Cuts an λ* selbst (entspricht Z3 um λ* ungestört).

Maße je Arm: G = LB(Master + Cut) − LB(Master) des Cuts, den der Arm einfügen würde (0 ohne Cut; Master des Ankers aus
dem Cut-Protokoll, `n_eps.MasterInkr`), q = h(Cut)/h*, Zahl der Szenario-MILPs, Zeit.

Vorab-Regel (von Claude gesetzt 10.12., wie im Plan „liegt das Modell klar schlechter als σ 0,3, kein Online-Test“):
Freigabe für den Online-Test, außer ΣG(Z3_c) liegt mindestens 3 % unter ΣG(Z3_s0.3) und das 90-%-Intervall des
Cluster-Bootstraps über Instanzen (2.000 Ziehungen) der relativen Änderung liegt ganz unter 0. RLS, σ 0,1 und p1 nur
beschreibend.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_b alle <lauf1> <lauf_zv> [--parallel 8] [--teile 2] [--je N] [--label L] [--mit-s0]
  python -m netz_sslp.ridge_b alle --fortsetzen netz_sslp/ridge_b/<ordner>
  python -m netz_sslp.ridge_b bericht netz_sslp/ridge_b/<ordner>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import sys
import time
import zlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from netz_sslp.ridge_daten import EPS, _speichern, zustaende
from netz_sslp.ridge_zv import RUNDEN, _boot, _pool, _vorhersage

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_b"
ARME = ["Z3_c", "Z3_p1", "Z3_s0.1", "Z3_s0.3", "RLS"]
ARM_S0 = "Z3_s0"                             # nur mit --mit-s0 (Prüfung: muss G* treffen)
LIMIT = 600.0
SCHWELLE, BOOT_SEED = 0.03, 20261210
BEW_JE_PROBE = 3


def _stichprobe(meta: dict, name: str) -> list[int]:
    st = json.loads((SSLP / meta["lauf1"] / "stichprobe.json").read_text(encoding="utf-8"))[name]
    return st[:BEW_JE_PROBE] if meta.get("je") else st


def bewerten(ordner: Path, name: str, teil: int, teile: int) -> None:
    from sslp_wirte.cl import KonfigCL, _separation
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.n_eps import MasterInkr, ZustandN
    from netz_sslp.orakel_online import stoeren
    from netz_sslp.zentriert import zentrierte_separation
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    arme = meta["arme"]
    b, idx, lam_s, h_s = zustaende(name, None)
    pos = {int(i): k for k, i in enumerate(idx)}
    alle_i = _stichprobe(meta, name)
    g = np.linspace(0, len(alle_i), teile + 1).round().astype(int)
    ids = alle_i[g[teil]:g[teil + 1]]
    vor = {z: _vorhersage(SSLP / meta["lauf_zv"], z, name) for z in ("c", "p1")}
    inst, env = instanz(name), umgebung(1)
    mi = MasterInkr(inst, b, env)
    k_cl = KonfigCL(early=True)
    n, A = len(ids), len(arme)
    E = dict(idx=np.array(ids), runde=b["runde"][ids], G_stern=np.full(n, np.nan), lb0=np.full(n, np.nan),
             lb0_gesp=np.full(n, np.nan), q=np.full((n, A), np.nan), G=np.full((n, A), np.nan),
             milps=np.full((n, A), np.nan), zeit=np.full((n, A), np.nan), cut=np.zeros((n, A), bool))
    t_teil = time.time()
    for a, i in enumerate(ids):
        k = pos[i]
        s = int(b["s"][i])
        x, th = np.asarray(b["x"][i], float), float(b["theta"][i])
        liste = b["steig_daten"][b["steig_s"] == s][: int(b["n_steig"][i])]
        hist = [list(map(float, r)) for r in b["hist_daten"][b["hist_s"] == s][: int(b["n_hist"][i])]]
        basis = [np.asarray(liste[int(t)], float) for t in b["basis_idx"][i, : int(b["n_basis"][i])]]
        z = SimpleNamespace(inst=inst, env=env, szen={s: Szenario(inst, s, env)}, n_unter=0)
        zn = np.random.default_rng([zlib.crc32(name.encode()), i]).standard_normal(inst.m)   # wie zentriert_offline
        E["lb0"][a] = mi.bis(int(b["n_master"][i]))
        E["lb0_gesp"][a] = float(b["master_wert"][i])
        zs = ZustandN(z.szen[s], b, i, h_s[k], EPS)
        E["G_stern"][a] = mi.gewinn(s, lam_s[k], zs.q_von(lam_s[k]))[0]
        zentren = {"Z3_c": vor["c"][i], "Z3_p1": vor["p1"][i], "Z3_s0": lam_s[k],
                   "Z3_s0.1": stoeren(lam_s[k], 0.1, th, zn), "Z3_s0.3": stoeren(lam_s[k], 0.3, th, zn)}
        for ja, arm in enumerate(arme):
            t0 = time.time()
            zt = dict(cut_lp=0.0, unter=0.0)
            rest = lambda: max(LIMIT - (time.time() - t0), 0.0)
            h_kopie = [list(r) for r in hist]
            if arm == "RLS":
                e = _separation(z, s, basis, h_kopie, x.tolist(), th, k_cl, rest, zt)
            else:
                e = zentrierte_separation(z, s, basis, zentren[arm], h_kopie, x.tolist(), th, k_cl, rest, zt, "Z3")
            E["zeit"][a, ja], E["milps"][a, ja] = time.time() - t0, e["schritte"]
            if e["cut"]:
                lam = -np.asarray(e["pi"], float) / e["pi0"]
                qc = float(e["L"]) / e["pi0"]
                E["cut"][a, ja] = True
                E["q"][a, ja] = (qc + float(lam @ x) - th) / h_s[k]
                E["G"][a, ja] = mi.gewinn(s, lam, qc)[0]
            else:
                E["q"][a, ja], E["G"][a, ja] = 0.0, 0.0
        if (a + 1) % 10 == 0 or a + 1 == n:
            print(f"{name} Teil {teil}: {a + 1}/{n}, {time.time() - t_teil:.0f} s", flush=True)
    (ordner / "bewertung").mkdir(exist_ok=True)
    _speichern(ordner / "bewertung" / f"{name}_t{teil}.npz", **E)


def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    arme = meta["arme"]
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    zl = ["# Ridge-Pipeline, Stufe B: Z3 um die Ridge-Vorhersage", "",
          f"Lauf `{ordner.name}`, {meta.get('rechner', '?')}, Zustände aus `{meta['lauf1']}`, Vorhersagen aus "
          f"`{meta['lauf_zv']}`" + (f" (Probe, {BEW_JE_PROBE} Zustände je Instanz)" if meta.get("je") else "")
          + f". Dauer {meta.get('zeit_s', float('nan')) / 60:.0f} min. Verfahren und Vorab-Regel im Kopf von "
          "`netz_sslp/ridge_b.py`."]
    if not R:
        (ordner / "ERGEBNIS.md").write_text("\n".join(zl + ["", "Noch keine Bewertung."]) + "\n", encoding="utf-8")
        return
    A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
    inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
    rd, Gs = A["runde"], A["G_stern"]
    zl += ["", f"{len(rd)} Zustände auf {len(np.unique(inst))} Instanzen. ΣG/ΣG*: Gewinn des eingefügten Cuts relativ "
           "zum Cut an λ*; q = h(Cut)/h*; ohne Cut G = q = 0.", ""]
    for rn, lo, hi in RUNDEN:
        w = (rd >= lo) & (rd <= hi)
        if not w.any():
            continue
        zl += [f"## Runde {rn} (n = {w.sum()})", "",
               "| Arm | ΣG/ΣG* | G/G* Median | G = 0 | q Median | q ≥ 0,9 | MILPs Mittel | Zeit Mittel (s) |",
               "|---|--:|--:|--:|--:|--:|--:|--:|"]
        for j, arm in enumerate(arme):
            G = A["G"][w, j]
            zl.append(f"| {arm} | {np.sum(G) / np.sum(Gs[w]):.3f} | {np.median(G / Gs[w]):.3f} | "
                      f"{np.mean(G <= 1e-9 * np.maximum(Gs[w], 1)):.2f} | {np.median(A['q'][w, j]):.2f} | "
                      f"{np.mean(A['q'][w, j] >= 0.9):.2f} | {np.mean(A['milps'][w, j]):.2f} | "
                      f"{np.mean(A['zeit'][w, j]):.2f} |")
        zl.append("")
    rng = np.random.default_rng(BOOT_SEED)
    j = {a: k for k, a in enumerate(arme)}
    zl += ["## Vergleiche (ΣG, alle Runden; 90-%-Cluster-Bootstrap über Instanzen)", "",
           "| Vergleich | Änderung ΣG | 90-%-Intervall | Einzeln besser / schlechter |", "|---|--:|--:|--:|"]
    erg = {}
    for neu, alt in (("Z3_c", "Z3_s0.3"), ("Z3_c", "RLS"), ("Z3_c", "Z3_s0.1"), ("Z3_p1", "Z3_c")):
        rel, lo, hi = _boot(A["G"][:, j[alt]], A["G"][:, j[neu]], inst, rng)
        erg[(neu, alt)] = (rel, lo, hi)
        gn, ga = A["G"][:, j[neu]], A["G"][:, j[alt]]
        zl.append(f"| {neu} gegen {alt} | {rel:+.1%} | [{lo:+.1%}; {hi:+.1%}] | "
                  f"{int(np.sum(gn > ga * (1 + 1e-9) + 1e-12))} / {int(np.sum(gn < ga * (1 - 1e-9) - 1e-12))} |")
    rel, lo, hi = erg[("Z3_c", "Z3_s0.3")]
    sperre = rel <= -SCHWELLE and hi < 0
    zl += ["", "## Vorab-Regel", "",
           f"Freigabe außer ΣG(Z3_c) mindestens {SCHWELLE:.0%} unter ΣG(Z3_s0.3) mit 90-%-Intervall ganz unter 0: "
           f"Änderung {rel:+.1%} [{lo:+.1%}; {hi:+.1%}].", "",
           f"**{'Keine Freigabe für den Online-Test.' if sperre else 'Freigabe für den Online-Test.'}**"]
    lb_abw = np.max(np.abs(A["lb0"] - A["lb0_gesp"]) / np.maximum(np.abs(A["lb0_gesp"]), 1.0))
    zl += ["", f"Prüfung: Master-Wiederaufbau größte relative Abweichung {lb_abw:.1e}."]
    if ARM_S0 in j:
        d = np.max(np.abs(A["G"][:, j[ARM_S0]] - Gs) / np.maximum(np.abs(Gs), 1e-9))
        zl.append(f"Prüfung Z3 um λ* ungestört gegen G*: größte relative Abweichung {d:.1e}.")
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


def alle(lauf1: Path | None, lauf_zv: Path | None, parallel: int, teile: int, je: int | None, label: str | None,
         mit_s0: bool, fortsetzen: Path | None) -> None:
    if fortsetzen:
        ordner = fortsetzen.resolve()
        meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    else:
        lauf1, lauf_zv = lauf1.resolve(), lauf_zv.resolve()
        m1 = json.loads((lauf1 / "meta.json").read_text(encoding="utf-8"))
        ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
        ordner.mkdir(parents=True)
        meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), lauf1=str(lauf1.relative_to(SSLP)),
                    lauf_zv=str(lauf_zv.relative_to(SSLP)), instanzen=m1["instanzen"], je=je, teile=teile,
                    arme=ARME + ([ARM_S0] if mit_s0 else []), rechner=f"{platform.node()} ({platform.platform()})")
    teile = meta["teile"]

    def sichern():
        (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")

    sichern()
    t0 = time.time()
    fehler = _pool(ordner, [(f"bewertung_{n}_t{t}", ["bewerten", str(ordner), n, str(t), str(teile)])
                            for t in range(teile) for n in meta["instanzen"]
                            if not (ordner / "bewertung" / f"{n}_t{t}.npz").exists()], parallel,
                   modul="netz_sslp.ridge_b")
    meta["zeit_s"] = meta.get("zeit_s", 0.0) + time.time() - t0
    meta["fehler"] = fehler
    sichern()
    bericht(ordner)
    print(f"Lauf fertig: {ordner}" + (f" (Fehlschläge: {fehler})" if fehler else ""), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "bewerten", "bericht"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--teile", type=int, default=2)
    ap.add_argument("--je", type=int, default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--mit-s0", action="store_true")
    ap.add_argument("--fortsetzen", type=Path, default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        r = [Path(p) for p in a.rest]
        alle(r[0] if r else None, r[1] if len(r) > 1 else None, a.parallel, a.teile, a.je, a.label, a.mit_s0,
             a.fortsetzen)
    elif a.modus == "bewerten":
        bewerten(Path(a.rest[0]), a.rest[1], int(a.rest[2]), int(a.rest[3]))
    else:
        bericht(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
