"""Ridge-Pipeline, Schritt 1: Trainingsdaten (RIDGE_PLAN.md; SSLP, Gurobi 10, 09.12.2026).

Zustände: alle mit λ*-Label auf den 12 erzeugten Instanzen gen101–gen112 (|S| = 50, `vorversuch_netz/daten_v2`,
RLS-Pfade; etwa 9.080). Je Zustand:
1. **Merkmale** A–D (`ridge_merkmale.merkmale`, derselbe Code-Pfad wie später online in NLrb), Ziel u* = slog(λ*·sk).
2. **Startmodell** für das Projektionslabel: Ridge (alle Familien, quadratisch) auf λ*, Vorhersage λ̂0 außerhalb der
   Stichprobe (3 Faltungen über Instanzen wie im Plan, α innen).
3. **MILP-Teil** (`n_eps`), je Zustand mit eigenem Schnittebenen-Vorrat:
   - h(λ*) per MILP (Prüfung gegen h* des Labels), Master des Ankers schrittweise aus dem Cut-Protokoll (Prüfung
     LB = gespeicherter Masterwert), Mastergewinn G(λ*) = LB(Master + Cut) − LB(Master);
   - **λ_c**: bis zu K = 3 Aufstiege. Aufstieg k maximiert über N_0,01 die kleinste Höhe des Cuts über der bisherigen
     Hülle φ_s an den Punkten x^1..x^k, zu denen der Master nach den vorigen Cuts ausweicht (x^1 nach dem Cut von λ*),
     mit proximalem Strafterm (γ/2)·RMS_slog(λ − λ*)², γ = 1. λ_c = Kandidat (λ* oder Aufstieg) mit dem größten
     Wert G/(p_s·h*) − Strafe, also echter Mastergewinn mit derselben Gleichstandsregel. Steht der Master nach dem
     Cut (x^1 = x̂), ist λ_c = λ*.
   - **Projektionslabel, Runde 1**: Projektion von λ̂0 auf N_0,01 (gewichtetes L2 im slog-Maß; Rückfall Strecke zu λ*),
     dazu G(λ_p).
4. **Bewertungsstichprobe** für Stufe A.ZV: 500 Zustände, je Instanz gleich viele, fester Zufall.
5. **Bericht** mit Prüfungen.

Warum die Ausweichbewegung: Der Anker x̂ ist das Optimum des erzeugenden Master-LP (x_M = x̂, θ_M,s = θ̂_s). Ein
Mastergewinn bei stehendem Master wäre genau h(λ), also wieder λ*. Ohne Strafterm ist das Maximum nicht eindeutig
(flache Strahlen) und hängt an einer willkürlichen Box.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_daten schaetzen
  python -m netz_sslp.ridge_daten alle [--parallel 48] [--teile 4] [--je N] [--label L]   # --je N: Probe, N je Instanz
  python -m netz_sslp.ridge_daten alle --fortsetzen netz_sslp/ridge_daten/<ordner>
  python -m netz_sslp.ridge_daten bericht netz_sslp/ridge_daten/<ordner>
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
from pathlib import Path

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_daten"
EPS, GAMMA, K_AUF = 0.01, 1.0, 3
STICHPROBE = 500
RUNDEN = (("1", 1, 1), ("2–3", 2, 3), ("≥ 4", 4, 10 ** 9), ("alle", 1, 10 ** 9))


def gen_instanzen() -> list[str]:
    from vorversuch_netz.erfassung import ZUSATZ
    return list(ZUSATZ)


def _speichern(pfad: Path, **arr) -> None:
    tmp = pfad.with_suffix(".tmp.npz")
    np.savez(tmp, **arr)
    os.replace(tmp, pfad)


def zustaende(name: str, je: int | None):
    """(b, Positionen k im Label, Zustandsindizes i (zeitlich sortiert), λ*, h*)."""
    from vorversuch_netz.erfassung import DATEN_V2
    from netz_sslp.spann_tests import LABELS, labels_laden
    b = np.load(DATEN_V2 / f"{name}.npz")
    lidx, llam, lh = labels_laden(LABELS)[name]
    ordnung = np.argsort(lidx, kind="stable")
    if je:
        ordnung = ordnung[np.unique(np.linspace(0, len(ordnung) - 1, je).round().astype(int))]
    return b, lidx[ordnung].astype(int), np.asarray(llam[ordnung], float), np.asarray(lh[ordnung], float)


# ---------------------------------------------------------------- 1. Merkmale
def merkmale_instanz(ordner: Path, name: str, je: int | None) -> None:
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.ridge_merkmale import lp_bei, merkmale, skala, slog, szenario_merkmale
    b, idx, lam_s, h_s = zustaende(name, je)
    inst, env = instanz(name), umgebung(1)
    szen, szm = {}, {}
    X, U, SK, dq = [], [], [], 0.0
    for i, ls in zip(idx, lam_s):
        s, x, th, r = int(b["s"][i]), np.asarray(b["x"][i], float), float(b["theta"][i]), int(b["runde"][i])
        sz = szen.setdefault(s, Szenario(inst, s, env))
        lp = lp_bei(sz, x)
        dq = max(dq, abs(lp.wert - float(b["q_lp"][i])))
        prev = np.asarray(b["lam_prev"][i], float) if bool(b["hat_prev"][i]) else None
        frueher = [j for j in range(i) if int(b["runde"][j]) == r and bool(b["cut"][j]) and int(b["s"][j]) != s]
        mit = np.mean(b["lam_cl"][frueher], 0) if frueher else None
        if s not in szm:
            szm[s] = szenario_merkmale(inst, s)
        X.append(merkmale(inst, s, x, th, r, lp, prev, mit, len(frueher), szm[s]))
        sk = skala(inst.m, th)
        SK.append(sk)
        U.append(slog(ls * sk))
    _speichern(ordner / "merkmale" / f"{name}.npz", idx=idx, s=b["s"][idx], runde=b["runde"][idx], X=np.array(X, dtype=np.float32),
               u_stern=np.array(U), lam_stern=lam_s, h_stern=h_s, sk=np.array(SK), theta=b["theta"][idx],
               lp_abw=dq)
    print(f"{name}: Merkmale für {len(idx)} Zustände, LP-Wert gegen gespeichert max {dq:.1e}", flush=True)


def laden_merkmale(ordner: Path) -> list[dict]:
    zl = []
    for f in sorted((ordner / "merkmale").glob("*.npz")):
        if f.name.endswith(".tmp.npz"):
            continue
        M = np.load(f)
        for k in range(len(M["idx"])):
            zl.append(dict(name=f.stem, k=k, i=int(M["idx"][k]), runde=int(M["runde"][k]), X=M["X"][k].astype(float),
                           u=M["u_stern"][k], sk=float(M["sk"][k])))
    return zl


# ---------------------------------------------------------------- 2. Startmodell
def startmodell(ordner: Path, modell: str = "quad") -> dict:
    from netz_sslp.ridge import ausserhalb
    from netz_sslp.ridge_merkmale import NAMEN, islog
    zl = laden_merkmale(ordner)
    alphas = ausserhalb(zl, np.arange(len(NAMEN)), modell, "u")
    (ordner / "start").mkdir(exist_ok=True)
    for name in sorted({z["name"] for z in zl}):
        teil = [z for z in zl if z["name"] == name]
        _speichern(ordner / "start" / f"{name}.npz", idx=np.array([z["i"] for z in teil]),
                   lam_hat0=np.array([islog(z["u_hat"]) / z["sk"] for z in teil]),
                   u_hat0=np.array([z["u_hat"] for z in teil]))
    d = np.concatenate([z["u_hat"] - z["u"] for z in zl])
    info = dict(modell=modell, alphas={str(k): v for k, v in alphas.items()}, sigma_oof=float(np.sqrt(np.mean(d ** 2))))
    print(f"Startmodell {modell}: α je Faltung {alphas}, σ zu λ* außerhalb der Stichprobe {info['sigma_oof']:.3f}",
          flush=True)
    return info


# ---------------------------------------------------------------- 3. MILP-Teil
def milp_teil(ordner: Path, name: str, teil: int, teile: int, je: int | None) -> None:
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.n_eps import MasterInkr, ZustandN
    from netz_sslp.ridge_merkmale import skala, slog
    b, idx, lam_s, h_s = zustaende(name, je)
    St = np.load(ordner / "start" / f"{name}.npz")
    assert np.array_equal(St["idx"], idx)
    grenzen = np.linspace(0, len(idx), teile + 1).round().astype(int)
    auswahl = range(grenzen[teil], grenzen[teil + 1])
    inst, env = instanz(name), umgebung(1)
    mi = MasterInkr(inst, b, env)
    szen = {}
    n, m = len(auswahl), inst.m
    A = dict(idx=idx[list(auswahl)], h_lam_stern=np.full(n, np.nan), lb0=np.full(n, np.nan),
             lb0_gesp=np.full(n, np.nan), G_stern=np.full(n, np.nan), steht=np.zeros(n, bool),
             lam_c=np.full((n, m), np.nan), G_c=np.full(n, np.nan), quelle_c=np.zeros(n, int),
             strafe_c=np.zeros(n), luecke_c=np.full(n, np.nan), rand_c=np.zeros(n, bool),
             lam_p=np.full((n, m), np.nan), art_p=np.full(n, -9), G_p=np.full(n, np.nan),
             milps=np.zeros(n, int), zeit=np.zeros(n))
    t_teil = time.time()
    for a, k in enumerate(auswahl):
        t0 = time.time()
        i, ls, hs = int(idx[k]), lam_s[k], h_s[k]
        s = int(b["s"][i])
        ps = float(inst.p[s])
        sz = szen.setdefault(s, Szenario(inst, s, env))
        A["lb0"][a] = mi.bis(int(b["n_master"][i]))
        A["lb0_gesp"][a] = float(b["master_wert"][i])
        zn = ZustandN(sz, b, i, hs, EPS)
        sk = skala(m, zn.th)
        q_s = zn.q_von(ls)
        A["h_lam_stern"][a] = zn.h_aus_q(ls, q_s) / hs
        G0, xn = mi.gewinn(s, ls, q_s)
        A["G_stern"][a] = G0
        # λ_c
        best = (G0 / (ps * hs), ls, G0, 0, 0.0, np.nan, False)
        punkte = []
        for it in range(K_AUF):
            if np.abs(xn - zn.x).max() < 1e-9:
                A["steht"][a] = it == 0
                break
            punkte.append((xn, mi.huelle(s, xn)))
            r = zn.aufstieg(env, punkte, ls, q_s, GAMMA)
            if r is None:
                break
            c, q, _, strafe, luecke, rand = r
            G, xn = mi.gewinn(s, c, q)
            wert = G / (ps * hs) - strafe
            if wert > best[0] + 1e-9:
                best = (wert, c, G, it + 1, strafe, luecke, rand)
        _, A["lam_c"][a], A["G_c"][a], A["quelle_c"][a], A["strafe_c"][a], A["luecke_c"][a], A["rand_c"][a] = best
        # Projektionslabel, Runde 1
        c0 = np.asarray(St["lam_hat0"][k], float)
        w = sk / (1.0 + np.abs(c0 * sk))
        lp_, art, q_p = zn.projektion(env, c0, ls, w)
        A["lam_p"][a], A["art_p"][a] = lp_, art
        A["G_p"][a] = mi.gewinn(s, lp_, q_p)[0] if np.isfinite(q_p) else (G0 if art == -1 else np.nan)
        A["milps"][a], A["zeit"][a] = zn.milps, time.time() - t0
        if (a + 1) % 25 == 0 or a + 1 == n:
            print(f"{name} Teil {teil}: {a + 1}/{n} Zustände, {time.time() - t_teil:.0f} s", flush=True)
    _speichern(ordner / "milp" / f"{name}_t{teil}.npz", **A)


# ---------------------------------------------------------------- 4. Stichprobe
def stichprobe(ordner: Path, instanzen: list[str], je: int | None) -> None:
    ziel = STICHPROBE if not je else max(1, min(STICHPROBE, je * len(instanzen) // 4))
    aus = {}
    for n, name in enumerate(instanzen):
        _, idx, _, _ = zustaende(name, je)
        rng = np.random.default_rng([20261209, n])
        anz = ziel // len(instanzen) + (1 if n < ziel % len(instanzen) else 0)
        aus[name] = sorted(int(v) for v in rng.choice(idx, size=min(anz, len(idx)), replace=False))
    (ordner / "stichprobe.json").write_text(json.dumps(aus, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- 5. Bericht
def _rms(v):
    return float(np.sqrt(np.mean(np.square(v)))) if len(v) else float("nan")


def bericht(ordner: Path) -> None:
    from netz_sslp.ridge_merkmale import NAMEN, FAMILIE, slog
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    zeilen = []
    for name in meta["instanzen"]:
        M = np.load(ordner / "merkmale" / f"{name}.npz")
        St = np.load(ordner / "start" / f"{name}.npz")
        teile = [np.load(f) for f in sorted((ordner / "milp").glob(f"{name}_t*.npz")) if ".tmp" not in f.name]
        if not teile:
            continue
        T = {k: np.concatenate([t[k] for t in teile]) for k in teile[0].files}
        pos = {int(i): k for k, i in enumerate(M["idx"])}
        for a, i in enumerate(T["idx"]):
            k = pos[int(i)]
            sk = float(M["sk"][k])
            u_s, u_h = M["u_stern"][k], St["u_hat0"][k]
            d = lambda lam, u_ref: slog(np.asarray(lam) * sk) - u_ref
            zeilen.append(dict(name=name, runde=int(M["runde"][k]), m=len(u_s), h=T["h_lam_stern"][a],
                               lb_abw=abs(T["lb0"][a] - T["lb0_gesp"][a]) / max(abs(T["lb0_gesp"][a]), 1.0),
                               G_s=T["G_stern"][a], G_c=T["G_c"][a], G_p=T["G_p"][a], steht=T["steht"][a],
                               quelle=T["quelle_c"][a], rand=T["rand_c"][a], luecke=T["luecke_c"][a],
                               art=T["art_p"][a], milps=T["milps"][a], zeit=T["zeit"][a],
                               d_c=d(T["lam_c"][a], u_s), d_hs=u_h - u_s, d_ph=d(T["lam_p"][a], u_h),
                               d_ps=d(T["lam_p"][a], u_s)))
    Z = zeilen
    n_soll = sum(len(np.load(ordner / "merkmale" / f"{n}.npz")["idx"]) for n in meta["instanzen"])
    zl = ["# Ridge-Pipeline, Schritt 1: Trainingsdaten", "",
          f"Lauf `{ordner.name}`, {meta.get('rechner', '?')}, {len(meta['instanzen'])} Instanzen "
          f"({'Probe, ' + str(meta['je']) + ' Zustände je Instanz' if meta.get('je') else 'alle Zustände mit λ*'}), "
          f"{len(Z)} von {n_soll} Zuständen mit MILP-Teil. Dauer {meta.get('zeit_s', float('nan')) / 3600:.1f} h. "
          f"ε = {EPS}, γ = {GAMMA}, bis zu {K_AUF} Aufstiege. Verfahren im Kopf von `netz_sslp/ridge_daten.py`.", ""]
    if not Z:
        (ordner / "ERGEBNIS.md").write_text("\n".join(zl + ["Noch keine MILP-Ergebnisse."]) + "\n", encoding="utf-8")
        return
    A = {k: np.array([z[k] for z in Z]) for k in ("runde", "h", "lb_abw", "G_s", "G_c", "G_p", "steht", "quelle",
                                                  "rand", "luecke", "art", "milps", "zeit")}
    lp_abw = max(float(np.load(ordner / "merkmale" / f"{n}.npz")["lp_abw"]) for n in meta["instanzen"])
    st = meta.get("start", {})
    zl += ["## Prüfungen", "",
           f"- Merkmale: {len(NAMEN)} Spalten (A {np.sum(FAMILIE == 'A')}, B {np.sum(FAMILIE == 'B')}, "
           f"C {np.sum(FAMILIE == 'C')}, D {np.sum(FAMILIE == 'D')}); Rekurs-LP gegen gespeichertes Q^LP: größte "
           f"Abweichung {lp_abw:.1e}.",
           f"- Master-Wiederaufbau: größte relative Abweichung vom gespeicherten Masterwert {A['lb_abw'].max():.1e}.",
           f"- h(λ*)/h* per MILP: Median {np.nanmedian(A['h']):.3f}, Bereich {np.nanmin(A['h']):.3f}–"
           f"{np.nanmax(A['h']):.3f}; unter 0,99 (λ* selbst nicht in N_0,01, dann λ_c = λ*): "
           f"{np.mean(A['h'] < 0.99 - 1e-3):.3f}.",
           f"- Startmodell ({st.get('modell', '?')}, α je Faltung {st.get('alphas')}): σ zu λ* außerhalb der Stichprobe "
           f"{st.get('sigma_oof', float('nan')):.3f}.",
           f"- Projektionslabel: c0 schon in N_0,01 {np.mean(A['art'] == 0):.2f}, Projektion bestätigt "
           f"{np.mean(A['art'] == 1):.2f}, Strecke {np.mean(A['art'] == 2):.2f}, nichts bestätigt (λ*) "
           f"{np.mean(A['art'] == -1):.2f}.",
           f"- λ_c: Master steht nach dem λ*-Cut {A['steht'].mean():.2f}; λ_c ≠ λ* {np.mean(A['quelle'] > 0):.2f}; "
           f"Box berührt {A['rand'].mean():.3f}; Restlücke des Aufstiegs (Median, Anteil > 0,01) "
           f"{np.nanmedian(A['luecke']):.1e} / {np.nanmean(A['luecke'] > 0.01):.2f}.",
           f"- MILPs je Zustand: Mittel {A['milps'].mean():.1f}, Median {np.median(A['milps']):.0f}, "
           f"max {A['milps'].max()}; Zeit je Zustand Mittel {A['zeit'].mean():.1f} s, "
           f"Summe {A['zeit'].sum() / 3600:.1f} CPU-h.", "",
           "## Labels je Runde", "",
           "σ = RMS im slog-Raum über alle Koordinaten. G = Mastergewinn LB(Master + Cut) − LB(Master).", "",
           "| Runde | Zustände | σ(λ̂0, λ*) | σ(λ_c, λ*) | σ(λ_p, λ̂0) | σ(λ_p, λ*) | λ_c ≠ λ* | G_c / G* Median | "
           "G_c / G* ≥ 1,05 | G_p / G* Median |", "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for rn, lo, hi in RUNDEN:
        w = np.flatnonzero((A["runde"] >= lo) & (A["runde"] <= hi))
        if not len(w):
            continue
        cat = lambda key: np.concatenate([Z[j][key] for j in w])
        ok = w[A["G_s"][w] > 1e-9]
        rc, rp = A["G_c"][ok] / A["G_s"][ok], A["G_p"][ok] / A["G_s"][ok]
        zl.append(f"| {rn} | {len(w)} | {_rms(cat('d_hs')):.3f} | {_rms(cat('d_c')):.3f} | {_rms(cat('d_ph')):.3f} | "
                  f"{_rms(cat('d_ps')):.3f} | {np.mean(A['quelle'][w] > 0):.2f} | {np.nanmedian(rc):.3f} | "
                  f"{np.nanmean(rc >= 1.05):.2f} | {np.nanmedian(rp):.3f} |")
    zl += ["", f"Zustände mit G* ≈ 0 (aus den Verhältnissen ausgenommen): {np.mean(A['G_s'] <= 1e-9):.2f}.", ""]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


# ---------------------------------------------------------------- Ablauf
def _pool(ordner: Path, auftraege: list[tuple[str, list[str]]], parallel: int) -> list[str]:
    """auftraege: (Name, Argumente für `python -m netz_sslp.ridge_daten`); gibt die Fehlschläge zurück."""
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    (ordner / "logs").mkdir(exist_ok=True)
    offen, laufend, fehler, t0 = list(auftraege), [], [], time.time()
    while offen or laufend:
        while offen and len(laufend) < parallel:
            n, args = offen.pop(0)
            log = open(ordner / "logs" / f"{n}.log", "w")
            laufend.append((subprocess.Popen([sys.executable, "-m", "netz_sslp.ridge_daten"] + args, cwd=SSLP,
                                             stdout=log, stderr=subprocess.STDOUT, env=env), n, log))
        time.sleep(2)
        for p in [p for p in laufend if p[0].poll() is not None]:
            p[2].close()
            laufend.remove(p)
            if p[0].returncode != 0:
                fehler.append(p[1])
            print(f"{p[1]}: Rückgabe {p[0].returncode} nach {time.time() - t0:.0f} s", flush=True)
    return fehler


def alle(parallel: int, teile: int, je: int | None, label: str | None, fortsetzen: Path | None) -> None:
    if fortsetzen:
        ordner = fortsetzen.resolve()
        meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
        je, teile = meta.get("je"), meta["teile"]
    else:
        ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
        meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), instanzen=gen_instanzen(), je=je,
                    teile=teile, eps=EPS, gamma=GAMMA, k_auf=K_AUF,
                    rechner=f"{platform.node()} ({platform.platform()})")
    for d in ("merkmale", "start", "milp"):
        (ordner / d).mkdir(parents=True, exist_ok=True)
    (ordner / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    t0 = time.time()
    je_arg = ["--je", str(je)] if je else []
    inst = meta["instanzen"]
    if not (ordner / "stichprobe.json").exists():
        stichprobe(ordner, inst, je)
    fehler = _pool(ordner, [(f"merkmale_{n}", ["merkmale", str(ordner), n] + je_arg) for n in inst
                            if not (ordner / "merkmale" / f"{n}.npz").exists()], parallel)
    if fehler:
        sys.exit(f"Merkmale fehlgeschlagen: {fehler}")
    if not all((ordner / "start" / f"{n}.npz").exists() for n in inst):
        meta["start"] = startmodell(ordner)
        (ordner / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    auftraege = [(f"milp_{n}_t{t}", ["milp", str(ordner), n, str(t), str(teile)] + je_arg) for n in inst
                 for t in range(teile) if not (ordner / "milp" / f"{n}_t{t}.npz").exists()]
    auftraege.sort(key=lambda a: int(a[0].rsplit("_t", 1)[1]))      # Teile verschränkt über die Instanzen
    fehler = _pool(ordner, auftraege, parallel)
    meta["zeit_s"] = meta.get("zeit_s", 0.0) + time.time() - t0
    meta["fehler"] = fehler
    (ordner / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    bericht(ordner)
    print(f"Lauf fertig: {ordner}" + (f" (Fehlschläge: {fehler})" if fehler else ""), flush=True)


def schaetzen() -> None:
    n = sum(len(zustaende(name, None)[1]) for name in gen_instanzen())
    s_je = 22.4                     # Probe Mac 09.12. (`--je 6`, 72 Zustände, 8 Prozesse): 31 MILPs, 22,4 s je Zustand
    print(f"{n} Zustände auf {len(gen_instanzen())} Instanzen, {s_je} s je Zustand (Probe Mac): {n * s_je / 3600:.0f} "
          f"CPU-h → WS08 mit 48 Prozessen etwa {n * s_je / 3600 / 48:.1f}–{n * s_je / 3600 / 48 * 1.5:.1f} h. "
          "Merkmale und Startmodell: Minuten (Startmodell bis etwa 6 GB Speicher).")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "merkmale", "milp", "bericht", "schaetzen"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--parallel", type=int, default=48)
    ap.add_argument("--teile", type=int, default=4)
    ap.add_argument("--je", type=int, default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--fortsetzen", type=Path, default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        alle(a.parallel, a.teile, a.je, a.label, a.fortsetzen)
    elif a.modus == "merkmale":
        merkmale_instanz(Path(a.rest[0]), a.rest[1], a.je)
    elif a.modus == "milp":
        milp_teil(Path(a.rest[0]), a.rest[1], int(a.rest[2]), int(a.rest[3]), a.je)
    elif a.modus == "bericht":
        bericht(Path(a.rest[0]).resolve())
    else:
        schaetzen()


if __name__ == "__main__":
    main()
