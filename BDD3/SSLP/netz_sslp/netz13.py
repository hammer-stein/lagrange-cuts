"""Netzverfahren 1–3: Daten, Faltungsmodelle und Offline-Bericht (NETZ13_LUECKEN.md; SSLP, Gurobi 10, 13.12.2026).

Ablauf (`alle`, Ordner netz_sslp/netz13/<zeit>_<label>/):
1. **daten:** NLrb-Zustände (`nlrb_daten/20261210-120044`) ohne Labelfehler, Merkmale F = Kern A–D + E3 + E7
   (`nlrb_labels/20261210-190747`), Ziel U = slog(λ*·sk) (Nutzerentscheid 13.12.: Label λ*), dazu slog(λ_c·sk) für
   K37, Gruppen (gleicher Aufruf: Instanz, Durchlauf, Zeilen des Masters am Anker), Kanten- und Kundendaten je
   Instanz → `daten.npz`.
2. **k37:** Ridge K37 (quadratisch, Kern + E3 + E7, Ziel λ_c, wie `ridge_online.anpassen`) je Faltung F0–F2 auf den 8
   anderen Instanzen, α per innerer Kreuzvalidierung über die beiden anderen Faltungen → `modelle/k37_F<f>.npz`
   (Format von `RidgeVorschlag`) und Vorhersagen aller Zustände.
3. **zwischen:** je Faltung und Zustand die Zwischenrelaxation bei λ₀ = K37-Vorhersage der Faltung (z, L_rel) →
   `unroll_F<f>.npz` (Eingabe von Netz 3, K = 1 Schritt).
4. **training** (Unterprozesse mit torch, `netz13_torch`): je Faltung gnn und szen mit und ohne E3, szen0 (Kontrolle
   ohne Attention, mit E3), unroll (mit E3, Start K37).
5. **Empfehlung E3** (Regel vorab, Nutzerentscheid 13.12.: jedes Netz offline mit und ohne E3, Kosten gehen ein):
   Für gnn und szen wird die Variante mit E3 empfohlen, wenn ihr σ zu λ* außerhalb der Stichprobe in Runde ≥ 4
   höchstens 0,95-mal so groß ist wie ohne E3 (E3 kostet online etwa 19 % der Wirtszeit); sonst ohne E3.
6. **pruefen:** numpy-Vorwärtsrechnung (`netz13_np`, so läuft es im Wirt) gegen die torch-Vorhersagen, für alle
   trainierten Modelle (jede Variante kann online gehen).
7. **bericht:** σ zu λ* je Netz (außerhalb der Stichprobe, Runden), Lernfehler, Epochen, Kosten der
   Zwischenrelaxation. **Danach Halt** (Nutzerentscheid 13.12.): Prüfung nach `reihung/PROTOKOLL.md`, „Halt nach dem
   Training“; der Nutzer entscheidet E3 je Netz und die Netze für den Online-Lauf.
8. **waehlen** (erst nach dem Entscheid): schreibt den Entscheid in `wahl.json` und `modelle.json` für den
   Freigabelauf (`gesamtzeit.lauf --stufe 5`, der ohne Entscheid nicht startet).

Aufruf (aus BDD3/SSLP, .venv-g10; torch in der Umgebung von --torch-python):
  python -m netz_sslp.netz13 alle [--label L] [--parallel 12] [--threads 4] [--torch-python PFAD] [--je N --epochen N]
  python -m netz_sslp.netz13 alle --fortsetzen netz_sslp/netz13/<ordner>
  python -m netz_sslp.netz13 bericht netz_sslp/netz13/<ordner>
  python -m netz_sslp.netz13 pruefen netz_sslp/netz13/<ordner>      (Empfehlung und Prüfung aller Modelle neu)
  python -m netz_sslp.netz13 endmodelle netz_sslp/netz13/<ordner> --torch-python PFAD   (Endmodelle für |S| = 200)
  python -m netz_sslp.netz13 waehlen netz_sslp/netz13/<ordner> --gnn mit|ohne --szen mit|ohne [--netze gnn,szen,unroll]
         --grund "…"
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

from netz_sslp import netz13_np as N

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "netz13"
DATEN = "netz_sslp/nlrb_daten/20261210-120044"
LABELS = "netz_sslp/nlrb_labels/20261210-190747"
FALTEN = (0, 1, 2)
TRAIN = [("gnn", True), ("gnn", False), ("szen", True), ("szen", False), ("szen0", True), ("unroll", True)]
E3_FAKTOR = 0.95
PRUEF_TOL = 1e-4
RUNDEN = (("alle", 1, 10 ** 9), ("1", 1, 1), ("2–3", 2, 3), ("≥ 4", 4, 10 ** 9))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def kenn(netz: str, mit_e3: bool) -> str:
    return f"{netz}{'' if mit_e3 else '_ohne_e3'}"


def _speichern(pfad: Path, **arr) -> None:
    tmp = pfad.with_suffix(".tmp.npz")
    np.savez(tmp, **arr)
    os.replace(tmp, pfad)


# ---------------------------------------------------------------- 1. Daten
def daten(lauf: Path, je: int | None) -> None:
    from netz_sslp.nlrb_labels import laden
    from netz_sslp.ridge import faltung
    from netz_sslp.ridge_merkmale import skala, slog
    from vorversuch_netz.erfassung import instanz
    namen = sorted(json.loads((SSLP / LABELS / "meta.json").read_text(encoding="utf-8"))["instanzen"])
    M, NK = N.M_MAX, N.N_MAX
    Z = {k: [] for k in ("F", "U", "Uc", "x", "m", "inst", "s", "runde", "n_master", "theta", "sk", "h_null", "idx")}
    E = np.zeros((len(namen), NK, M, 2), np.float32)
    S = 50
    C = np.zeros((len(namen), S, NK, 3), np.float32)
    nk = np.zeros(len(namen), int)
    for ii, name in enumerate(namen):
        inst = instanz(name)
        assert inst.S == S and inst.m <= M and inst.n <= NK
        E[ii, :inst.n, :inst.m] = N.kanten(inst)
        for s in range(S):
            C[ii, s, :inst.n] = N.kunden(inst, s)
        nk[ii] = inst.n
        b, T = np.load(SSLP / DATEN / name / "zustaende.npz"), laden(SSLP / LABELS, name)
        ordnung = np.argsort(T["idx"])
        ok = ordnung[~T["fehler"][ordnung].astype(bool)]
        if je:
            ok = ok[np.unique(np.linspace(0, len(ok) - 1, je).round().astype(int))]
        for a in ok:
            i, m = int(T["idx"][a]), inst.m
            th = float(b["theta"][i])
            sk = skala(m, th)
            F = np.zeros((M, 31), np.float32)
            F[:m] = np.column_stack([np.asarray(b["X"][i], float), T["E"][a].astype(float)])
            pad = lambda v: np.concatenate([np.asarray(v, float), np.zeros(M - m)])
            Z["F"].append(F)
            Z["U"].append(pad(slog(np.asarray(b["lam_stern"][i], float) * sk)))
            Z["Uc"].append(pad(slog(np.asarray(T["lam_c"][a], float) * sk)))
            Z["x"].append(pad(b["x"][i]))
            for k, v in (("m", m), ("inst", ii), ("s", int(b["s"][i])), ("runde", int(b["runde"][i])),
                         ("n_master", int(b["n_master"][i])), ("theta", th), ("sk", sk),
                         ("h_null", float(b["h_stern"][i]) <= 1e-9), ("idx", i)):
                Z[k].append(v)
        print(f"Daten {name}: {len(ok)} Zustände", flush=True)
    A = {k: np.asarray(v) for k, v in Z.items()}
    schluessel = np.stack([A["inst"], A["runde"], A["n_master"]], 1)
    _, A["grp"] = np.unique(schluessel, axis=0, return_inverse=True)
    A["grp"] = A["grp"].reshape(-1)
    _speichern(lauf / "daten.npz", **A, E=E, C=C, n_kunden=nk, namen=np.array(namen),
               faltung=np.array([faltung(n) for n in namen]))


# ---------------------------------------------------------------- 2. K37 je Faltung
def k37(lauf: Path) -> None:
    from netz_sslp.ridge import ALPHAS, Ridge, Summen, form
    from netz_sslp.ridge_merkmale import NAMEN
    from netz_sslp.ridge_online import E3N, E7N
    Z = np.load(lauf / "daten.npz")
    F, Uc, m, inst, fal = Z["F"], Z["Uc"], Z["m"], Z["inst"], Z["faltung"]
    S, umax = {}, {}
    for ii in np.unique(inst):
        S[ii], umax[ii] = Summen(form(F[0, :1].astype(float), "quad").shape[1]), 0.0
        for k in np.flatnonzero(inst == ii):
            X, u = F[k, :m[k]].astype(float), Uc[k, :m[k]]
            S[ii].dazu(form(X, "quad"), u)
            umax[ii] = max(umax[ii], float(np.abs(u).max()))
    summe = lambda ns: sum((S[n] for n in ns[1:]), S[ns[0]])
    (lauf / "modelle").mkdir(exist_ok=True)
    (lauf / "vorhersagen").mkdir(exist_ok=True)
    info = {}
    for f in FALTEN:
        lern = [ii for ii in S if fal[ii] != f]
        innen = sorted({int(fal[ii]) for ii in lern})
        se = [sum(Ridge(summe([n for n in lern if fal[n] != g]), a).sse(summe([n for n in lern if fal[n] == g]))
                  for g in innen) for a in ALPHAS]
        alpha = ALPHAS[int(np.argmin(se))]
        r = Ridge(summe(lern), alpha)
        u_max = max(umax[n] for n in lern)
        np.savez(lauf / "modelle" / f"k37_F{f}.npz", a=r.a, b=r.b, alpha=alpha, u_max=u_max,
                 namen=np.array(list(NAMEN) + E3N + E7N))
        P = np.zeros_like(Uc)
        for k in range(len(Uc)):
            P[k, :m[k]] = np.clip(form(F[k, :m[k]].astype(float), "quad") @ r.a + r.b, -u_max, u_max)
        np.savez(lauf / "vorhersagen" / f"k37_F{f}.npz", P=P)
        info[f"F{f}"] = dict(alpha=alpha, u_max=u_max)
        print(f"K37 F{f}: α {alpha:g}", flush=True)
    (lauf / "modelle" / "k37.json").write_text(json.dumps(info, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- 3. Zwischenrelaxation je Faltung
def job_zwischen(lauf: Path, name: str, f: int) -> None:
    from netz_sslp.netz13_online import Zwischen
    from netz_sslp.ridge_merkmale import islog
    from sslp_wirte.modell import umgebung
    from vorversuch_netz.erfassung import instanz
    Z = np.load(lauf / "daten.npz")
    ii = list(Z["namen"]).index(name)
    ks = np.flatnonzero(Z["inst"] == ii)
    P = np.load(lauf / "vorhersagen" / f"k37_F{f}.npz")["P"]
    inst, env = instanz(name), umgebung(1)
    zw = {}
    z = np.zeros((len(ks), N.M_MAX), np.float32)
    hrel, zeit = np.zeros(len(ks)), np.zeros(len(ks))
    t_job = time.time()
    for a, k in enumerate(ks):
        t0 = time.time()
        m, s = int(Z["m"][k]), int(Z["s"][k])
        x, th, sk = Z["x"][k, :m], float(Z["theta"][k]), float(Z["sk"][k])
        lam0 = islog(P[k, :m].astype(float)) / sk
        if s not in zw:
            zw[s] = Zwischen(inst, s, env)
        zk, wert = zw[s].auswerten(lam0)
        z[a, :m], hrel[a] = zk, N.hrel_skaliert(wert, lam0, x, th)
        zeit[a] = time.time() - t0
        if (a + 1) % 200 == 0:
            print(f"{name} F{f}: {a + 1}/{len(ks)}, {time.time() - t_job:.0f} s", flush=True)
    (lauf / "zwischen").mkdir(exist_ok=True)
    _speichern(lauf / "zwischen" / f"{name}_F{f}.npz", k=ks, z=z, hrel=hrel, zeit=zeit)


def zwischen_sammeln(lauf: Path) -> None:
    Z = np.load(lauf / "daten.npz")
    for f in FALTEN:
        P = np.load(lauf / "vorhersagen" / f"k37_F{f}.npz")["P"]
        z, hrel, zeit = np.zeros_like(P), np.zeros(len(P)), np.zeros(len(P))
        for name in Z["namen"]:
            T = np.load(lauf / "zwischen" / f"{name}_F{f}.npz")
            z[T["k"]], hrel[T["k"]], zeit[T["k"]] = T["z"], T["hrel"], T["zeit"]
        _speichern(lauf / f"unroll_F{f}.npz", u0=P, z=z, hrel=hrel, zeit=zeit)


# ---------------------------------------------------------------- Prozesse
def _pool(lauf: Path, auftraege: list[tuple[str, list[str]]], parallel: int) -> list[str]:
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    (lauf / "logs").mkdir(exist_ok=True)
    offen, laufend, fehler = list(auftraege), [], []
    while offen or laufend:
        while offen and len(laufend) < parallel:
            n, befehl = offen.pop(0)
            log = open(lauf / "logs" / f"{n}.log", "w", encoding="utf-8")
            laufend.append((subprocess.Popen(befehl, cwd=SSLP, stdout=log, stderr=subprocess.STDOUT, env=env), n, log))
        time.sleep(2)
        for p in [p for p in laufend if p[0].poll() is not None]:
            p[2].close()
            laufend.remove(p)
            if p[0].returncode != 0:
                fehler.append(p[1])
                print(f"Fehler in {p[1]} (Rückgabe {p[0].returncode}), siehe logs/{p[1]}.log", flush=True)
            else:
                print(f"fertig: {p[1]}", flush=True)
    return fehler


# ---------------------------------------------------------------- 5.–7. Wahl, Prüfung, Bericht
def _sigma(P: np.ndarray, U: np.ndarray, m: np.ndarray, sel: np.ndarray) -> float:
    fm = np.arange(U.shape[1])[None] < m[sel][:, None]
    return float(np.sqrt(np.sum(((P[sel] - U[sel]) ** 2) * fm) / max(fm.sum(), 1)))


def sigmas(lauf: Path, kn: str) -> dict:
    """σ zu λ* außerhalb der Stichprobe (je Zustand die Faltung, in der seine Instanz Test war) je Runde, und Lernfehler
    (gepoolt über die Faltungen, auf den jeweiligen Lerninstanzen)."""
    Z = np.load(lauf / "daten.npz")
    U, m, inst, rd, fal = Z["U"], Z["m"], Z["inst"], Z["runde"], Z["faltung"]
    oof, lern = np.zeros_like(U), []
    for f in FALTEN:
        P = np.load(lauf / "vorhersagen" / f"{kn}_F{f}.npz")["P"]
        t = fal[inst] == f
        oof[t] = P[t]
        lern.append((P, ~t))
    aus = {rn: _sigma(oof, U, m, np.flatnonzero((rd >= lo) & (rd <= hi))) for rn, lo, hi in RUNDEN}
    se = sum(np.sum(((P[w] - U[w]) ** 2) * (np.arange(U.shape[1])[None] < m[w][:, None])) for P, w in lern)
    nn = sum(np.sum(np.arange(U.shape[1])[None] < m[w][:, None]) for _, w in lern)
    aus["lern"] = float(np.sqrt(se / nn))
    return aus


def empfehlung(lauf: Path) -> dict:
    """Empfehlung E3 nach der Vorab-Regel; entschieden wird nach dem Halt (`waehlen`). Eine automatische Wahl der
    ersten Fassung (Commit 22e958b, ohne Feld „entschieden“) wird zu `*_automatisch.json` umbenannt, nicht gelöscht."""
    alt = lauf / "wahl.json"
    if alt.exists() and "entschieden" not in json.loads(alt.read_text(encoding="utf-8")):
        for n in ("wahl", "modelle"):
            if (lauf / f"{n}.json").exists():
                os.replace(lauf / f"{n}.json", lauf / f"{n}_automatisch.json")
    w = dict(entschieden=False)
    for netz in ("gnn", "szen"):
        mit, ohne = sigmas(lauf, kenn(netz, True))["≥ 4"], sigmas(lauf, kenn(netz, False))["≥ 4"]
        w[netz] = dict(empfehlung_mit_e3=bool(mit <= E3_FAKTOR * ohne), sigma_mit=mit, sigma_ohne=ohne)
    w["unroll"] = dict(empfehlung_mit_e3=True)
    (lauf / "wahl.json").write_text(json.dumps(w, indent=1), encoding="utf-8")
    return w


def waehlen(lauf: Path, gnn: str, szen: str, netze: list[str], grund: str) -> dict:
    """Entscheid des Nutzers nach dem Halt: E3 je Netz und Netze für den Online-Lauf → wahl.json, modelle.json."""
    w = json.loads((lauf / "wahl.json").read_text(encoding="utf-8"))
    p = json.loads((lauf / "pruefung.json").read_text(encoding="utf-8"))
    wahl_e3 = dict(gnn=gnn == "mit", szen=szen == "mit", unroll=True)
    if not netze or set(netze) - set(wahl_e3):
        sys.exit(f"--netze muss aus gnn, szen, unroll bestehen: {netze}")
    for netz in netze:
        kn = kenn(netz, wahl_e3[netz])
        if p.get(kn, 1.0) > PRUEF_TOL:
            sys.exit(f"{kn}: Prüfung numpy gegen torch nicht bestanden ({p.get(kn)})")
        w[netz]["mit_e3"] = wahl_e3[netz]
    w.update(entschieden=True, netze=netze, grund=grund, zeit=dt.datetime.now().isoformat(timespec="seconds"))
    (lauf / "wahl.json").write_text(json.dumps(w, indent=1, ensure_ascii=False), encoding="utf-8")
    modelle_json(lauf, w)
    return w


def pruefen(lauf: Path, je: int = 8) -> dict:
    """numpy (Wirt) gegen torch: je trainiertem Modell und Faltung `je` Zustände bzw. Gruppen der Testinstanzen."""
    Z = np.load(lauf / "daten.npz")
    F, m, inst, fal, s, x, grp = Z["F"], Z["m"], Z["inst"], Z["faltung"], Z["s"], Z["x"], Z["grp"]
    aus = {}
    for netz, e3 in TRAIN:
        kn = kenn(netz, e3)
        d = 0.0
        for f in FALTEN:
            W = N.laden(lauf / "modelle" / f"{kn}_F{f}.npz")
            sp = np.asarray(W["meta_spalten"], int)
            P = np.load(lauf / "vorhersagen" / f"{kn}_F{f}.npz")["P"]
            test = np.flatnonzero(fal[inst] == f)
            wahl_k = test[np.linspace(0, len(test) - 1, je).round().astype(int)]
            if netz in ("szen", "szen0"):
                for g in np.unique(grp[wahl_k]):
                    ks = np.flatnonzero(grp == g)
                    mm = int(m[ks[0]])
                    u = N.szen(W, F[ks][:, :mm][:, :, sp].astype(float), attention=netz == "szen")
                    d = max(d, float(np.abs(u - P[ks, :mm]).max()))
                continue
            if netz == "unroll":
                Uz = np.load(lauf / f"unroll_F{f}.npz")
            for k in wahl_k:
                mm = int(m[k])
                Fk = F[k, :mm][:, sp].astype(float)
                if netz == "gnn":
                    nk = int(Z["n_kunden"][inst[k]])
                    u = N.gnn(W, Fk, Z["E"][inst[k], :nk, :mm].astype(float), Z["C"][inst[k], s[k], :nk].astype(float))
                else:
                    u = N.unroll(W, Fk, Uz["u0"][k, :mm].astype(float), x[k, :mm], Uz["z"][k, :mm].astype(float),
                                 float(Uz["hrel"][k]))
                d = max(d, float(np.abs(u - P[k, :mm]).max()))
        aus[kn] = d
    (lauf / "pruefung.json").write_text(json.dumps(aus, indent=1), encoding="utf-8")
    return aus


def modelle_json(lauf: Path, w: dict) -> dict:
    rel = lauf.relative_to(SSLP).as_posix()
    mj = {netz: dict(modell=f"{rel}/modelle/{kenn(netz, w[netz]['mit_e3'])}_F{{f}}.npz") for netz in w["netze"]}
    if "unroll" in mj:
        mj["unroll"]["start_modell"] = f"{rel}/modelle/k37_F{{f}}.npz"
    mj["k37"] = dict(modell=f"{rel}/modelle/k37_F{{f}}.npz")
    (lauf / "modelle.json").write_text(json.dumps(mj, indent=1), encoding="utf-8")
    return mj


def bericht(lauf: Path) -> str:
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    Z = np.load(lauf / "daten.npz")
    zl = ["# Netzverfahren 1–3: Faltungsmodelle und Offline-Bericht", "",
          f"Lauf `{lauf.name}`, {meta.get('rechner', '?')}, {len(Z['U'])} NLrb-Zustände aus `{DATEN}`"
          + (f" (Probe, {meta['je']} je Instanz)" if meta.get("je") else "") + ". Verfahren im Kopf von "
          "`netz_sslp/netz13.py`, Netze in `netz_sslp/netz13_np.py`.", "",
          "## σ zu λ* (slog-Maß, außerhalb der Stichprobe: je Instanz das Modell der Faltung, in der sie Test war)", "",
          "| Modell | alle | Runde 1 | Runde 2–3 | Runde ≥ 4 | Lernfehler |", "|---|--:|--:|--:|--:|--:|"]
    namen = {"k37": "K37 (Ridge, Ziel λ_c; Start von unroll)", "gnn": "1 GNN mit E3", "gnn_ohne_e3": "1 GNN ohne E3",
             "szen": "2 Szenario-Attention mit E3", "szen_ohne_e3": "2 Szenario-Attention ohne E3",
             "szen0": "Kontrolle: Attention nur über Anlagen (DeepSets), mit E3", "unroll": "3 Unrolling (1 Schritt ab K37)"}
    for kn, txt in namen.items():
        if all((lauf / "vorhersagen" / f"{kn}_F{f}.npz").exists() for f in FALTEN):
            sg = sigmas(lauf, kn)
            zl.append(f"| {txt} | " + " | ".join(f"{sg[r]:.3f}" for r, _, _ in RUNDEN) + f" | {sg['lern']:.3f} |")
    w = json.loads((lauf / "wahl.json").read_text(encoding="utf-8")) if (lauf / "wahl.json").exists() else None
    if w:
        zl += ["", f"## E3 (Empfehlung nach der Vorab-Regel: mit E3 nur bei σ Runde ≥ 4 ≤ {E3_FAKTOR:g} × ohne)", ""]
        for netz in ("gnn", "szen"):
            v = w[netz]
            zl.append(f"- {netz}: mit E3 {v['sigma_mit']:.3f}, ohne {v['sigma_ohne']:.3f} → Empfehlung "
                      f"**{'mit E3' if v['empfehlung_mit_e3'] else 'ohne E3'}**"
                      + (f"; Entscheid **{'mit E3' if v['mit_e3'] else 'ohne E3'}**" if w["entschieden"] and "mit_e3" in v
                         else ""))
        zl.append("- Entscheid Nutzer: " + (f"Netze {', '.join(w['netze'])} ({w['zeit']}): {w['grund']}" if w["entschieden"]
                                             else "**offen** (Halt nach dem Training)"))
    if (lauf / "pruefung.json").exists():
        p = json.loads((lauf / "pruefung.json").read_text(encoding="utf-8"))
        zl += ["", "Prüfung numpy (Wirt) gegen torch, größte Abweichung in slog: "
               + ", ".join(f"{k} {v:.1e}" for k, v in p.items())
               + (" (alle unter 1e-4)." if all(v <= PRUEF_TOL for v in p.values()) else " — **über 1e-4!**")]
    if (lauf / "unroll_F0.npz").exists():
        t = np.concatenate([np.load(lauf / f"unroll_F{f}.npz")["zeit"] for f in FALTEN])
        zl.append(f"Zwischenrelaxation: Median {1000 * np.median(t):.0f} ms, 90-%-Quantil {1000 * np.percentile(t, 90):.0f} ms "
                  "je Auswertung.")
    ep = []
    for f in sorted((lauf / "modelle").glob("*_F*.json")):
        if f.stem.startswith("k37"):
            continue
        i = json.loads(f.read_text(encoding="utf-8"))
        ep.append(f"{f.stem} {i['epochen']}")
    if ep:
        zl += ["", "Epochen (beste auf den Prüfinstanzen): " + ", ".join(ep) + "."]
    txt = "\n".join(zl) + "\n"
    (lauf / "ERGEBNIS.md").write_text(txt, encoding="utf-8")
    return txt


# ---------------------------------------------------------------- Endmodelle für |S| = 200 (14.12.2026)
def _ridge(lauf: Path, kn: str, sp: np.ndarray, ziel: str, faltenmodelle: bool) -> dict:
    """Ridge (quadratisch) auf den Merkmalsspalten `sp` (Kern A–D 0–25, E3 26–27, E7 28–30), Ziel U (λ*) oder Uc (λ_c). α per Kreuzvalidierung über die
    Faltungen; Endmodell `<kn>_alle.npz` auf allen 12 Instanzen, auf Wunsch auch Faltungsmodelle `<kn>_F<f>.npz` (für σ
    außerhalb der Stichprobe), Format von `RidgeVorschlag`."""
    from netz_sslp.ridge import ALPHAS, Ridge, Summen, form
    from netz_sslp.ridge_merkmale import NAMEN
    from netz_sslp.ridge_online import E3N, E7N
    Z = np.load(lauf / "daten.npz")
    F, U, m, inst, fal = Z["F"], Z[ziel], Z["m"], Z["inst"], Z["faltung"]
    S, umax = {}, {}
    for ii in np.unique(inst):
        S[ii], umax[ii] = Summen(form(F[0, :1][:, sp].astype(float), "quad").shape[1]), 0.0
        for k in np.flatnonzero(inst == ii):
            X, u = F[k, :m[k]][:, sp].astype(float), U[k, :m[k]]
            S[ii].dazu(form(X, "quad"), u)
            umax[ii] = max(umax[ii], float(np.abs(u).max()))
    summe = lambda ns: sum((S[n] for n in ns[1:]), S[ns[0]])
    alle_namen = list(NAMEN) + E3N + E7N
    assert len(alle_namen) == F.shape[2]
    namen = np.array([alle_namen[k] for k in sp])

    def anpassen(lern: list, endung: str) -> dict:
        gs = sorted({int(fal[ii]) for ii in lern})
        se = [sum(Ridge(summe([n for n in lern if fal[n] != g]), a).sse(summe([n for n in lern if fal[n] == g]))
                  for g in gs) for a in ALPHAS]
        alpha = ALPHAS[int(np.argmin(se))]
        r, u_max = Ridge(summe(lern), alpha), max(umax[n] for n in lern)
        np.savez(lauf / "modelle" / f"{kn}{endung}.npz", a=r.a, b=r.b, alpha=alpha, u_max=u_max, namen=namen)
        P = np.zeros_like(U)
        for k in range(len(U)):
            P[k, :m[k]] = np.clip(form(F[k, :m[k]][:, sp].astype(float), "quad") @ r.a + r.b, -u_max, u_max)
        np.savez(lauf / "vorhersagen" / f"{kn}{endung}.npz", P=P)
        return dict(alpha=alpha, u_max=u_max)

    info = {}
    if faltenmodelle:
        for f in FALTEN:
            info[f"F{f}"] = anpassen([ii for ii in S if fal[ii] != f], f"_F{f}")
    info["alle"] = anpassen(list(S), "_alle")
    (lauf / "modelle" / f"{kn}_alle_info.json").write_text(json.dumps(dict(ziel=ziel, spalten=[int(k) for k in sp], **info), indent=1),
                                                           encoding="utf-8")
    return info


def endmodelle(lauf: Path, threads: int, torch_py: str, epochen: int | None) -> dict:
    """Endmodelle für den Lauf auf |S| = 200 (Protokoll „Lauf |S| = 200“, 14.12.2026), alle auf den 12 gen-Instanzen:
    Netz 2 (Szenario-Attention ohne E3, also Kern A–D + E7, Ziel λ*), Kern-Ridge (dieselben Eingaben, Ziel λ*; Kostenkontrolle,
    dazu Faltungsmodelle für σ außerhalb der Stichprobe) und K37 (wie bisher, Ziel λ_c). Prüfung numpy gegen torch,
    `modelle_s200.json`, `ERGEBNIS_S200.md`."""
    t0 = time.time()
    (lauf / "modelle").mkdir(exist_ok=True)
    (lauf / "vorhersagen").mkdir(exist_ok=True)
    info = dict(kern=_ridge(lauf, "kern", N.spalten(False, 31), "U", True),      # Kern + E7 = Eingaben von Netz 2
                k37=_ridge(lauf, "k37", N.spalten(True, 31), "Uc", False))
    print(f"Ridge fertig: Kern α {info['kern']['alle']['alpha']:g}, K37 α {info['k37']['alle']['alpha']:g}", flush=True)
    if not (lauf / "modelle" / "szen_ohne_e3_alle.npz").exists():
        b = [torch_py, "-m", "netz_sslp.netz13_torch", str(lauf), "szen", "-1", "--ohne-e3", "--threads", str(threads)]
        b += ["--epochen", str(epochen)] if epochen else []
        if _pool(lauf, [("training_szen_ohne_e3_alle", b)], 1):
            sys.exit("Training szen_ohne_e3_alle fehlgeschlagen")
    # Prüfung numpy gegen torch über alle Gruppen (Aufrufe)
    Z = np.load(lauf / "daten.npz")
    W = N.laden(lauf / "modelle" / "szen_ohne_e3_alle.npz")
    sp = np.asarray(W["meta_spalten"], int)
    P = np.load(lauf / "vorhersagen" / "szen_ohne_e3_alle.npz")["P"]
    d = 0.0
    for g in np.unique(Z["grp"])[::7]:
        ks = np.flatnonzero(Z["grp"] == g)
        mm = int(Z["m"][ks[0]])
        u = N.szen(W, Z["F"][ks][:, :mm][:, :, sp].astype(float), attention=True)
        d = max(d, float(np.abs(u - P[ks, :mm]).max()))
    rel = lauf.relative_to(SSLP).as_posix()
    mj = dict(szen=dict(modell=f"{rel}/modelle/szen_ohne_e3_alle.npz"), kern=dict(modell=f"{rel}/modelle/kern_alle.npz"),
              k37=dict(modell=f"{rel}/modelle/k37_alle.npz"))
    (lauf / "modelle_s200.json").write_text(json.dumps(mj, indent=1), encoding="utf-8")
    sk, ss = sigmas(lauf, "kern"), sigmas(lauf, "szen_ohne_e3")
    tz = json.loads((lauf / "modelle" / "szen_ohne_e3_alle.json").read_text(encoding="utf-8"))
    zl = ["# Endmodelle für den Lauf auf |S| = 200", "",
          f"Lauf `{lauf.name}`, {dt.datetime.now():%Y-%m-%d %H:%M}, {time.time() - t0:.0f} s. Alle Modelle auf den 12 "
          "gen-Instanzen; Regeln `reihung/PROTOKOLL.md`, „Lauf |S| = 200“.", "",
          "| Modell | Eingaben | Ziel | α / Epochen |", "|---|---|---|--:|",
          f"| Netz 2 Szenario-Attention | Kern A–D + E7 | λ* | {tz['epochen']} Epochen |",
          f"| Kern-Ridge (Kostenkontrolle) | Kern A–D + E7 | λ* | α {info['kern']['alle']['alpha']:g} |",
          f"| K37 | Kern + E3 + E7 | λ_c | α {info['k37']['alle']['alpha']:g} |", "",
          "σ zu λ* außerhalb der Stichprobe (Faltungsmodelle, Runde alle / 1 / 2–3 / ≥ 4):", "",
          "- Netz 2 ohne E3: " + " / ".join(f"{ss[r]:.3f}" for r, _, _ in RUNDEN),
          "- Kern-Ridge: " + " / ".join(f"{sk[r]:.3f}" for r, _, _ in RUNDEN), "",
          f"Prüfung numpy (Wirt) gegen torch für Netz 2: größte Abweichung {d:.1e}"
          + (" (unter 1e-4)." if d <= PRUEF_TOL else " — **über 1e-4!**")]
    (lauf / "ERGEBNIS_S200.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl), flush=True)
    if d > PRUEF_TOL:
        sys.exit("numpy weicht von torch ab")
    return mj


# ---------------------------------------------------------------- Ablauf
def alle(label: str | None, parallel: int, threads: int, torch_py: str, je: int | None, epochen: int | None,
         fortsetzen: Path | None) -> Path:
    if fortsetzen:
        lauf = fortsetzen.resolve()
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        je, epochen = meta.get("je"), meta.get("epochen")
    else:
        lauf = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
        lauf.mkdir(parents=True)
        meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), daten=DATEN, labels=LABELS, je=je,
                    epochen=epochen, rechner=f"{platform.node()} ({platform.platform()})", schritte={})
    schreiben = lambda: (lauf / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    schreiben()
    t0 = time.time()
    if not (lauf / "daten.npz").exists():
        daten(lauf, je)
    if not (lauf / "modelle" / "k37.json").exists():
        k37(lauf)
    meta["schritte"]["daten_k37_s"] = time.time() - t0
    schreiben()
    namen = list(np.load(lauf / "daten.npz")["namen"])
    t0 = time.time()
    fehler = _pool(lauf, [(f"zwischen_{n}_F{f}", [sys.executable, "-m", "netz_sslp.netz13", "job_zwischen", str(lauf), n,
                                                  str(f)])
                          for f in FALTEN for n in namen if not (lauf / "zwischen" / f"{n}_F{f}.npz").exists()], parallel)
    if fehler:
        sys.exit(f"Zwischenrelaxation fehlgeschlagen: {fehler}")
    zwischen_sammeln(lauf)
    meta["schritte"]["zwischen_s"] = time.time() - t0
    schreiben()
    t0 = time.time()
    auftr = []
    for f in FALTEN:
        for netz, e3 in TRAIN:
            if (lauf / "modelle" / f"{kenn(netz, e3)}_F{f}.npz").exists():
                continue
            b = [torch_py, "-m", "netz_sslp.netz13_torch", str(lauf), netz, str(f), "--threads", str(threads)]
            b += ([] if e3 else ["--ohne-e3"]) + (["--epochen", str(epochen)] if epochen else [])
            auftr.append((f"training_{kenn(netz, e3)}_F{f}", b))
    fehler = _pool(lauf, auftr, max(1, parallel // max(threads, 1)))
    if fehler:
        sys.exit(f"Training fehlgeschlagen: {fehler}")
    meta["schritte"]["training_s"] = time.time() - t0
    schreiben()
    empfehlung(lauf)
    p = pruefen(lauf)
    meta["ende"] = dt.datetime.now().isoformat(timespec="seconds")
    meta["pruefung_ok"] = all(v <= PRUEF_TOL for v in p.values())
    schreiben()
    print(bericht(lauf))
    if not meta["pruefung_ok"]:
        sys.exit("numpy weicht von torch ab (siehe pruefung.json)")
    print(f"Lauf fertig: {lauf}", flush=True)
    print("HALT: Ergebnisse committen und pushen, dann auf den Entscheid des Nutzers warten (E3, Netze).", flush=True)
    return lauf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "job_zwischen", "bericht", "pruefen", "waehlen", "endmodelle"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--label", default=None)
    ap.add_argument("--parallel", type=int, default=12)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--torch-python", default=sys.executable)
    ap.add_argument("--je", type=int, default=None, help="nur Probe: Zustände je Instanz")
    ap.add_argument("--epochen", type=int, default=None, help="nur Probe: höchstens so viele Epochen")
    ap.add_argument("--fortsetzen", type=Path, default=None)
    ap.add_argument("--gnn", choices=["mit", "ohne"], default=None, help="waehlen: E3 für Netz 1")
    ap.add_argument("--szen", choices=["mit", "ohne"], default=None, help="waehlen: E3 für Netz 2")
    ap.add_argument("--netze", default="gnn,szen,unroll", help="waehlen: Netze für den Online-Lauf")
    ap.add_argument("--grund", default="", help="waehlen: Begründung des Entscheids")
    a = ap.parse_args()
    if a.modus == "alle":
        tp = os.path.abspath(a.torch_python) if os.sep in a.torch_python or "/" in a.torch_python else a.torch_python
        alle(a.label, a.parallel, a.threads, tp, a.je, a.epochen, a.fortsetzen)
    elif a.modus == "endmodelle":
        tp = os.path.abspath(a.torch_python) if os.sep in a.torch_python or "/" in a.torch_python else a.torch_python
        endmodelle(Path(a.rest[0]).resolve(), a.threads, tp, a.epochen)
    elif a.modus == "pruefen":                   # Empfehlung und Prüfung aller Modelle neu (Läufe der ersten Fassung)
        lauf = Path(a.rest[0]).resolve()
        empfehlung(lauf)
        pruefen(lauf)
        print(bericht(lauf))
    elif a.modus == "waehlen":
        if a.gnn is None or a.szen is None or not a.grund:
            sys.exit("waehlen braucht --gnn, --szen und --grund")
        lauf = Path(a.rest[0]).resolve()
        waehlen(lauf, a.gnn, a.szen, [n for n in a.netze.split(",") if n], a.grund)
        print(bericht(lauf))
    elif a.modus == "job_zwischen":
        job_zwischen(Path(a.rest[0]), a.rest[1], int(a.rest[2]))
    else:
        print(bericht(Path(a.rest[0]).resolve()))


if __name__ == "__main__":
    main()
