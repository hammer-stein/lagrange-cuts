"""Ridge-Pipeline, Schritt 1b (Fortsetzung): Labels λ_c und Merkmale E3/E7 auf den NLrb-Zuständen (RIDGE_PLAN.md; SSLP,
Gurobi 10, 10.12.2026; Teil der Nachtkette `gesamtzeit/kette_stufe3.py`).

Eingang: ein Lauf von `netz_sslp.nlrb_daten` (je Instanz `zustaende.npz` im Format von `daten_v2` plus λ*, h*, Kern-
Merkmale X, alle mit `fertig.json`). Je Zustand, **alle Zustände ohne Vorauswahl**:
- **λ_c** wie in `ridge_daten.milp_teil` (ε = 0,01, γ = 1, bis zu 3 Aufstiege, Master des Ankers schrittweise aus dem
  Cut-Protokoll, Kandidat mit dem größten G/(p_s·h*) − Strafe). Ohne Projektionslabel (Zielvariable ist λ_c).
  Zustände mit h* ≤ 1e-9 (das Orakel fand keinen Cut über θ̂): λ_c = λ* (kein Mastergewinn zu vergleichen).
- **E3 und E7** mit `ridge_online.e3` / `ridge_online.e7`, also genau wie später online im Ridge-Vorschlag (E7 aus dem
  Masterwert des ersten Zustands jeder Runde, wie `ridge_merkmale_e`).
- Kern-Merkmale A–D: die beim Mitschreiben online berechneten X (derselbe Code-Pfad wie im Ridge-Vorschlag).
Fehler in einem Zustand (Ausnahme in Gurobi) werden gezählt, der Zustand fällt heraus; über 1 % Ausfälle gilt der
Schritt als gescheitert (Rückgabe 1).

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.nlrb_labels alle netz_sslp/nlrb_daten/<lauf> [--parallel 60] [--teile 8] [--je N] [--aus O]
  python -m netz_sslp.nlrb_labels bericht netz_sslp/nlrb_labels/<ordner>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import subprocess
import sys
import time
import traceback
from pathlib import Path

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "nlrb_labels"
E_NAMEN = ["e3_ab", "e3_auf", "e7_anstieg", "e7_gesamt", "e7_ncuts"]
MAX_AUSFALL = 0.01


def _speichern(pfad: Path, **arr) -> None:
    tmp = pfad.with_suffix(".tmp.npz")
    np.savez(tmp, **arr)
    os.replace(tmp, pfad)


def auswahl(b, je: int | None) -> np.ndarray:
    k = len(b["s"])
    return np.unique(np.linspace(0, k - 1, je).round().astype(int)) if je else np.arange(k)


def erste_je_runde(b) -> dict[int, int]:
    r = np.asarray(b["runde"], int)
    return {int(t): int(np.flatnonzero(r == t)[0]) for t in np.unique(r)}


def teil(ordner: Path, name: str, t: int, teile: int) -> None:
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.n_eps import MasterInkr, ZustandN
    from netz_sslp.ridge_daten import EPS, GAMMA, K_AUF
    from netz_sslp.ridge_merkmale import skala
    from netz_sslp.ridge_online import e3, e7
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    b = np.load(SSLP / meta["daten"] / name / "zustaende.npz")
    idx = auswahl(b, meta.get("je"))
    g = np.linspace(0, len(idx), teile + 1).round().astype(int)
    idx = idx[g[t]:g[t + 1]]
    inst, env = instanz(name), umgebung(1)
    S, m = inst.S, inst.m
    mi = MasterInkr(inst, b, env)
    erst = erste_je_runde(b)
    lb_runde = {r: float(b["master_wert"][i]) for r, i in erst.items()}
    szen = {}
    n = len(idx)
    A = dict(idx=idx, lam_c=np.full((n, m), np.nan), E=np.full((n, m, len(E_NAMEN)), np.nan, dtype=np.float32),
             G_stern=np.full(n, np.nan), G_c=np.full(n, np.nan), quelle_c=np.zeros(n, int), steht=np.zeros(n, bool),
             h_null=np.zeros(n, bool), h_lam_stern=np.full(n, np.nan), lb_abw=np.full(n, np.nan),
             q_abw=np.full(n, np.nan), fehler=np.zeros(n, bool), milps=np.zeros(n, int), zeit=np.zeros(n))
    t_teil = time.time()
    for a, i in enumerate(idx):
        t0 = time.time()
        i = int(i)
        try:
            s, r = int(b["s"][i]), int(b["runde"][i])
            x, th = np.asarray(b["x"][i], float), float(b["theta"][i])
            ls, hs = np.asarray(b["lam_stern"][i], float), float(b["h_stern"][i])
            sz = szen.setdefault(s, Szenario(inst, s, env))
            # E3, E7 (wie online)
            q0 = sz.benders(x)[0]
            A["q_abw"][a] = abs(q0 - float(b["q_lp"][i]))
            A["E"][a] = np.column_stack([e3(sz, x, q0, skala(m, th)),
                                         e7({k: v for k, v in lb_runde.items() if k <= r}, r, int(b["n_master"][i]),
                                            S, m)])
            # λ_c
            lb0 = mi.bis(int(b["n_master"][i]))
            A["lb_abw"][a] = abs(lb0 - float(b["master_wert"][i])) / max(abs(float(b["master_wert"][i])), 1.0)
            if hs <= 1e-9:
                A["h_null"][a] = True
                A["lam_c"][a] = ls
                continue
            ps = float(inst.p[s])
            zn = ZustandN(sz, b, i, hs, EPS)
            q_s = zn.q_von(ls)
            A["h_lam_stern"][a] = zn.h_aus_q(ls, q_s) / hs
            G0, xn = mi.gewinn(s, ls, q_s)
            A["G_stern"][a] = G0
            best = (G0 / (ps * hs), ls, G0, 0)
            punkte = []
            for it in range(K_AUF):
                if np.abs(xn - zn.x).max() < 1e-9:
                    A["steht"][a] = it == 0
                    break
                punkte.append((xn, mi.huelle(s, xn)))
                erg = zn.aufstieg(env, punkte, ls, q_s, GAMMA)
                if erg is None:
                    break
                c, q, _, strafe, _, _ = erg
                G, xn = mi.gewinn(s, c, q)
                wert = G / (ps * hs) - strafe
                if wert > best[0] + 1e-9:
                    best = (wert, c, G, it + 1)
            _, A["lam_c"][a], A["G_c"][a], A["quelle_c"][a] = best
            A["milps"][a] = zn.milps
        except Exception:
            A["fehler"][a] = True
            A["lam_c"][a] = np.nan
            print(f"{name} Zustand {i}: Fehler\n{traceback.format_exc()}", flush=True)
        finally:
            A["zeit"][a] = time.time() - t0
        if (a + 1) % 50 == 0 or a + 1 == n:
            print(f"{name} Teil {t}: {a + 1}/{n} Zustände, {time.time() - t_teil:.0f} s", flush=True)
    (ordner / "teile").mkdir(exist_ok=True)
    _speichern(ordner / "teile" / f"{name}_t{t}.npz", **A)


def laden(ordner: Path, name: str) -> dict:
    T = [np.load(f) for f in sorted((ordner / "teile").glob(f"{name}_t*.npz")) if ".tmp" not in f.name]
    return {k: np.concatenate([x[k] for x in T]) for k in T[0].files}


def vollstaendig(ordner: Path) -> tuple[bool, str]:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    fehlt = [f"{n}_t{t}" for n in meta["instanzen"] for t in range(meta["teile"])
             if not (ordner / "teile" / f"{n}_t{t}.npz").exists()]
    if fehlt:
        return False, f"fehlende Teile: {fehlt}"
    n = f = 0
    for name in meta["instanzen"]:
        T = laden(ordner, name)
        n, f = n + len(T["idx"]), f + int(T["fehler"].sum())
    if n == 0 or f > MAX_AUSFALL * n:
        return False, f"{f} von {n} Zuständen mit Fehler (Grenze {MAX_AUSFALL:.0%})"
    return True, f"{n} Zustände, {f} mit Fehler"


def bericht(ordner: Path) -> str:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    ok, text = vollstaendig(ordner)
    zl = ["# NLrb-Zustände: Labels λ_c und Merkmale E3/E7", "",
          f"Lauf `{ordner.name}`, {meta.get('rechner', '?')}, Daten `{meta['daten']}`"
          + (f" (Probe, {meta['je']} Zustände je Instanz)" if meta.get("je") else " (alle Zustände)")
          + f", Dauer {meta.get('zeit_s', float('nan')) / 3600:.2f} h. Vollständig: {'ja' if ok else 'nein'} ({text}). "
          "Verfahren im Kopf von `netz_sslp/nlrb_labels.py`.", "",
          "| Instanz | Zustände | Fehler | h* ≤ 1e-9 | Master-Prüfung (max rel.) | LP-Prüfung (max) | h(λ*)/h* Median | "
          "Master steht | λ_c ≠ λ* | G_c / G* Median | MILPs je Zustand | CPU-h |",
          "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for name in meta["instanzen"]:
        if not list((ordner / "teile").glob(f"{name}_t*.npz")):
            zl.append(f"| {name} | – | | | | | | | | | | |")
            continue
        T = laden(ordner, name)
        w = ~T["fehler"] & ~T["h_null"]
        g = w & (T["G_stern"] > 1e-9)
        nm = lambda v: f"{np.nanmedian(v):.3f}" if np.any(np.isfinite(v)) else "–"
        zl.append(f"| {name} | {len(T['idx'])} | {int(T['fehler'].sum())} | {int(T['h_null'].sum())} | "
                  f"{np.nanmax(T['lb_abw']):.1e} | {np.nanmax(T['q_abw']):.1e} | {nm(T['h_lam_stern'][w])} | "
                  f"{np.mean(T['steht'][w]) if w.any() else float('nan'):.2f} | "
                  f"{np.mean(T['quelle_c'][w] > 0) if w.any() else float('nan'):.2f} | "
                  f"{nm(T['G_c'][g] / T['G_stern'][g])} | {T['milps'][w].mean() if w.any() else 0:.1f} | "
                  f"{T['zeit'].sum() / 3600:.2f} |")
    text = "\n".join(zl) + "\n"
    (ordner / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


def _pool(ordner: Path, auftraege: list[tuple[str, list[str]]], parallel: int) -> list[str]:
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    (ordner / "logs").mkdir(exist_ok=True)
    offen, laufend, fehler, t0 = list(auftraege), [], [], time.time()
    while offen or laufend:
        while offen and len(laufend) < parallel:
            n, args = offen.pop(0)
            log = open(ordner / "logs" / f"{n}.log", "w", encoding="utf-8")
            laufend.append((subprocess.Popen([sys.executable, "-m", "netz_sslp.nlrb_labels"] + args, cwd=SSLP,
                                             stdout=log, stderr=subprocess.STDOUT, env=env), n, log))
        time.sleep(2)
        for p in [p for p in laufend if p[0].poll() is not None]:
            p[2].close()
            laufend.remove(p)
            if p[0].returncode != 0:
                fehler.append(p[1])
            print(f"{p[1]}: Rückgabe {p[0].returncode} nach {time.time() - t0:.0f} s", flush=True)
    return fehler


def alle(daten: Path, parallel: int, teile: int, je: int | None, aus: Path | None) -> int:
    daten = daten.resolve()
    dm = json.loads((daten / "meta.json").read_text(encoding="utf-8"))
    ordner = (aus or AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}").resolve()
    if (ordner / "meta.json").exists():                 # Fortsetzen: fertige Teile bleiben
        meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    else:
        ordner.mkdir(parents=True, exist_ok=True)
        meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), daten=str(daten.relative_to(SSLP)),
                    instanzen=dm["instanzen"], teile=teile, je=je, e_namen=E_NAMEN,
                    rechner=f"{platform.node()} ({platform.platform()})")
    (ordner / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    t0 = time.time()
    auftraege = [(f"{n}_t{t}", ["teil", str(ordner), n, str(t), str(meta["teile"])]) for t in range(meta["teile"])
                 for n in meta["instanzen"] if not (ordner / "teile" / f"{n}_t{t}.npz").exists()]
    fehler = _pool(ordner, auftraege, parallel)
    meta["zeit_s"] = meta.get("zeit_s", 0.0) + time.time() - t0
    meta["fehler_jobs"] = fehler
    (ordner / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(bericht(ordner))
    ok, text = vollstaendig(ordner)
    print(f"Labels fertig: {ordner} ({'vollständig' if ok else 'NICHT vollständig'}: {text})", flush=True)
    return 0 if ok and not fehler else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "teil", "bericht"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--parallel", type=int, default=60)
    ap.add_argument("--teile", type=int, default=8)
    ap.add_argument("--je", type=int, default=None)
    ap.add_argument("--aus", type=Path, default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        sys.exit(alle(Path(a.rest[0]), a.parallel, a.teile, a.je, a.aus))
    elif a.modus == "teil":
        teil(Path(a.rest[0]), a.rest[1], int(a.rest[2]), int(a.rest[3]))
    else:
        print(bericht(Path(a.rest[0]).resolve()))


if __name__ == "__main__":
    main()
