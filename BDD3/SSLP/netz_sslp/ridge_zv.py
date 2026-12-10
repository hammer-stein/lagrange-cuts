"""Ridge-Pipeline, Stufe A.ZV: Wahl der Zielvariable (RIDGE_PLAN.md; SSLP, Gurobi 10, 10.12.2026).

Daten: Lauf von Schritt 1 (`netz_sslp/ridge_daten/<lauf>`: Merkmale A–D, λ*, λ_c, Projektionslabel, Bewertungs-
stichprobe). Je Zielvariable (ZV) eine Ridge mit allen Familien A–D, quadratisch, 3 Faltungen über Instanzen wie im
Plan, α innen (`ridge.ausserhalb`, speicherarm über Summen je Instanz):
- **stern**: Ziel λ*;
- **p1**: Projektionslabel nach einer Runde (Projektion der Vorhersage des λ*-Modells auf N_0,01, aus Schritt 1);
- **c**: Ziel λ_c (Schritt 1).

Bewertung auf der Bewertungsstichprobe (500 Zustände), je Vorhersage λ̂ außerhalb der Stichprobe:
- **G:** Mastergewinn des Cuts an λ̂, LB(Master + Cut) − LB(Master) (Cut θ_s ≥ Q_s(λ̂) + λ̂ᵀx mit Q_s per MILP-
  Schranke, Master des Ankers aus dem Cut-Protokoll), dazu G(λ*) als Bezug;
- h(λ̂)/h* zur Einordnung (Höhe am Anker, nicht entscheidend).

Entscheidungen des Nutzers vom 10.12.: Der Mastergewinn G entscheidet für alle ZVs (Abstand zu N_0,01 entfällt, er ist
im Kern ein Maß am Anker und bevorzugt das Projektionslabel von vornherein); das Projektionslabel nur mit einer Runde
(p1; Proben: p1 ≈ p3); Lauf auf dem Mac.

Vorab-Regel: Einfachheit λ* < Projektion < λ_c. Ausgehend von λ* ersetzt die nächste ZV die bisher gewählte nur, wenn
ΣG (über die Stichprobe) um mindestens 3 % höher ist und das 90-%-Intervall des Cluster-Bootstraps über Instanzen
(2.000 Ziehungen) der relativen Änderung ganz über 0 liegt. Sonst bleibt die einfachere.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_zv schaetzen <lauf1>
  python -m netz_sslp.ridge_zv alle <lauf1> [--parallel 8] [--teile 2] [--je N] [--label L]
  python -m netz_sslp.ridge_zv alle --fortsetzen netz_sslp/ridge_zv/<ordner>
  python -m netz_sslp.ridge_zv bericht netz_sslp/ridge_zv/<ordner>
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

from netz_sslp.ridge_daten import EPS, _speichern, laden_merkmale, zustaende

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_zv"
MODELL = "quad"
ZIELE = ("stern", "p1", "c")                 # Reihenfolge = Einfachheit
SCHWELLE_G, BOOT = 0.03, 2000
BEW_JE_PROBE = 3                             # Probe (--je): so viele Stichprobenzustände je Instanz bewerten
RUNDEN = (("1", 1, 1), ("2–3", 2, 3), ("≥ 4", 4, 10 ** 9), ("alle", 1, 10 ** 9))


def probe_bewertet(meta: dict, name: str) -> list[int]:
    """Bewertete Zustände der Instanz: die Stichprobe aus Schritt 1 (Probe: die ersten BEW_JE_PROBE davon)."""
    st = json.loads((SSLP / meta["lauf1"] / "stichprobe.json").read_text(encoding="utf-8"))[name]
    return st[:BEW_JE_PROBE] if meta.get("je") else st


def zustaende_zv(meta: dict, name: str):
    """Wie ridge_daten.zustaende; in der Probe nur die je-Auswahl plus die bewerteten Zustände."""
    b, idx, lam_s, h_s = zustaende(name, None)
    if meta.get("je"):
        keep = set(zustaende(name, meta["je"])[1].tolist()) | set(probe_bewertet(meta, name))
        w = np.array([int(i) in keep for i in idx])
        idx, lam_s, h_s = idx[w], lam_s[w], h_s[w]
    return b, idx, lam_s, h_s


def daten(meta: dict) -> list[dict]:
    """Zustände mit Merkmalen und den u-Zielen stern, p1, c (u = slog(λ·sk))."""
    from netz_sslp.ridge_merkmale import slog
    lauf = SSLP / meta["lauf1"]
    zl = laden_merkmale(lauf)
    if meta.get("je"):
        auswahl = {n: set(zustaende_zv(meta, n)[1].tolist()) for n in meta["instanzen"]}
        zl = [z for z in zl if z["i"] in auswahl[z["name"]]]
    for name in sorted({z["name"] for z in zl}):
        T = [np.load(f) for f in sorted((lauf / "milp").glob(f"{name}_t*.npz")) if ".tmp" not in f.name]
        T = {k: np.concatenate([t[k] for t in T]) for k in T[0].files}
        pos = {int(i): a for a, i in enumerate(T["idx"])}
        for z in (z for z in zl if z["name"] == name):
            a = pos[z["i"]]
            z["stern"] = z.pop("u")
            z["p1"] = slog(T["lam_p"][a] * z["sk"])
            z["c"] = slog(T["lam_c"][a] * z["sk"])
    return zl


def modelle(ordner: Path, meta: dict) -> dict:
    """Je ZV Ridge und Vorhersage außerhalb der Stichprobe für alle Zustände nach vorhersage/<ziel>/<name>.npz."""
    from netz_sslp.ridge import ausserhalb
    from netz_sslp.ridge_merkmale import NAMEN
    zl = daten(meta)
    info = {}
    for ziel in ZIELE:
        alphas = ausserhalb(zl, np.arange(len(NAMEN)), MODELL, ziel)
        (ordner / "vorhersage" / ziel).mkdir(parents=True, exist_ok=True)
        for name in sorted({z["name"] for z in zl}):
            teil = [z for z in zl if z["name"] == name]
            _speichern(ordner / "vorhersage" / ziel / f"{name}.npz", idx=np.array([z["i"] for z in teil]),
                       u_hat=np.array([z["u_hat"] for z in teil]), sk=np.array([z["sk"] for z in teil]))
        d = np.concatenate([z["u_hat"] - z[ziel] for z in zl])
        info[ziel] = dict(alphas={str(k): v for k, v in alphas.items()}, sigma_eigen=float(np.sqrt(np.mean(d ** 2))))
        print(f"Modell {ziel}: α je Faltung {alphas}, σ zum eigenen Label {info[ziel]['sigma_eigen']:.3f}", flush=True)
    return info


def _vorhersage(ordner: Path, ziel: str, name: str) -> dict[int, np.ndarray]:
    """Zustand i → λ̂ (Code-Vorzeichen)."""
    from netz_sslp.ridge_merkmale import islog
    V = np.load(ordner / "vorhersage" / ziel / f"{name}.npz")
    return {int(i): islog(u) / sk for i, u, sk in zip(V["idx"], V["u_hat"], V["sk"])}


# ---------------------------------------------------------------- Bewertung (Stichprobe)
def bewerten(ordner: Path, name: str, teil: int, teile: int) -> None:
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.n_eps import MasterInkr, ZustandN
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    b, idx, lam_s, h_s = zustaende_zv(meta, name)
    probe = set(probe_bewertet(meta, name))
    ks = [k for k, i in enumerate(idx) if int(i) in probe]
    grenzen = np.linspace(0, len(ks), teile + 1).round().astype(int)
    ks = ks[grenzen[teil]:grenzen[teil + 1]]
    ziele = meta.get("ziele", list(ZIELE))          # A.F nutzt dieselbe Bewertung mit eigenen Modellnamen
    vor = {z: _vorhersage(ordner, z, name) for z in ziele}
    inst, env = instanz(name), umgebung(1)
    mi = MasterInkr(inst, b, env)
    szen = {}
    n, A = len(ks), len(ziele)
    E = dict(idx=idx[ks], runde=b["runde"][idx[ks]], G_stern=np.full(n, np.nan), lb0=np.full(n, np.nan),
             lb0_gesp=np.full(n, np.nan), h=np.full((n, A), np.nan), G=np.full((n, A), np.nan),
             zeit=np.zeros((n, A)))
    t_teil = time.time()
    for a, k in enumerate(ks):
        i = int(idx[k])
        s = int(b["s"][i])
        sz = szen.setdefault(s, Szenario(inst, s, env))
        E["lb0"][a] = mi.bis(int(b["n_master"][i]))
        E["lb0_gesp"][a] = float(b["master_wert"][i])
        zn = ZustandN(sz, b, i, h_s[k], EPS)
        E["G_stern"][a] = mi.gewinn(s, lam_s[k], zn.q_von(lam_s[k]))[0]
        for ja, ziel in enumerate(ziele):
            t0 = time.time()
            c0 = vor[ziel][i]
            q0 = zn.q_von(c0)
            E["h"][a, ja] = zn.h_aus_q(c0, q0) / h_s[k]
            E["G"][a, ja] = mi.gewinn(s, c0, q0)[0]
            E["zeit"][a, ja] = time.time() - t0
        if (a + 1) % 10 == 0 or a + 1 == n:
            print(f"{name} Teil {teil}: Bewertung {a + 1}/{n}, {time.time() - t_teil:.0f} s", flush=True)
    (ordner / "bewertung").mkdir(exist_ok=True)
    _speichern(ordner / "bewertung" / f"{name}_t{teil}.npz", **E)


# ---------------------------------------------------------------- Bericht
def _boot(g_alt, g_neu, inst, rng) -> tuple[float, float, float]:
    """Relative Änderung ΣG_neu / ΣG_alt − 1 mit 90-%-Cluster-Bootstrap über Instanzen."""
    namen = np.unique(inst)
    je = {n: np.flatnonzero(inst == n) for n in namen}
    rel = lambda w: float(np.sum(g_neu[w]) / np.sum(g_alt[w]) - 1.0)
    z = [rel(np.concatenate([je[n] for n in rng.choice(namen, len(namen))])) for _ in range(BOOT)]
    return rel(np.arange(len(g_alt))), float(np.percentile(z, 5)), float(np.percentile(z, 95))


def bericht(ordner: Path) -> None:
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    R = [(f.stem.rsplit("_t", 1)[0], np.load(f)) for f in sorted((ordner / "bewertung").glob("*.npz"))
         if ".tmp" not in f.name]
    zl = ["# Ridge-Pipeline, Stufe A.ZV: Wahl der Zielvariable", "",
          f"Lauf `{ordner.name}`, {meta.get('rechner', '?')}, Daten aus `{meta['lauf1']}`"
          + (f" (Probe, {meta['je']} Zustände je Instanz, {BEW_JE_PROBE} bewertet)" if meta.get("je") else "")
          + f". Dauer {meta.get('zeit_s', float('nan')) / 3600:.1f} h. Ridge {MODELL}, alle Familien A–D, 3 Faltungen "
          "über Instanzen. Verfahren und Vorab-Regel im Kopf von `netz_sslp/ridge_zv.py`.", "", "## Modelle", ""]
    for z in ZIELE:
        info = meta.get("modelle", {}).get(z, {})
        zl.append(f"- {z}: α je Faltung {info.get('alphas')}, σ zum eigenen Label (alle Zustände, außerhalb der "
                  f"Stichprobe) {info.get('sigma_eigen', float('nan')):.3f}")
    if not R:
        (ordner / "ERGEBNIS.md").write_text("\n".join(zl + ["", "Noch keine Bewertung."]) + "\n", encoding="utf-8")
        return
    A = {k: np.concatenate([r[k] for _, r in R]) for k in R[0][1].files}
    inst = np.concatenate([[n] * len(r["idx"]) for n, r in R])
    rd, Gs = A["runde"], A["G_stern"]
    lb_abw = np.max(np.abs(A["lb0"] - A["lb0_gesp"]) / np.maximum(np.abs(A["lb0_gesp"]), 1.0))
    zl += ["", "## Mastergewinn der Vorhersagen auf der Bewertungsstichprobe", "",
           f"{len(rd)} Zustände auf {len(np.unique(inst))} Instanzen. G = LB(Master + Cut an λ̂) − LB(Master); "
           "Bezug G* = Gewinn des Cuts an λ* selbst (Obergrenze im Sinne des Labels, nicht des Gewinns).", "",
           "| ZV | Runde | Zustände | ΣG/ΣG* | G/G* Median | G/G* 10 % | G/G* 90 % | h(λ̂)/h* Median | s je Vorhersage |",
           "|---|---|--:|--:|--:|--:|--:|--:|--:|"]
    for ja, z in enumerate(ZIELE):
        for rn, lo, hi in RUNDEN:
            w = (rd >= lo) & (rd <= hi)
            if not w.any():
                continue
            q = A["G"][w, ja] / Gs[w]
            zl.append(f"| {z} | {rn} | {w.sum()} | {np.sum(A['G'][w, ja]) / np.sum(Gs[w]):.3f} | "
                      f"{np.median(q):.3f} | {np.percentile(q, 10):.3f} | {np.percentile(q, 90):.3f} | "
                      f"{np.median(A['h'][w, ja]):.2f} | {A['zeit'][w, ja].mean():.1f} |")
    rng = np.random.default_rng(20261210)
    gewaehlt = ZIELE[0]
    zl += ["", "## Vorab-Regel", "",
           f"Die aufwendigere ZV ersetzt die bisher gewählte nur bei ΣG mindestens {SCHWELLE_G:.0%} höher und "
           "90-%-Intervall des Cluster-Bootstraps über Instanzen ganz über 0. Reihenfolge: "
           + " → ".join(ZIELE) + ".", "",
           "| Vergleich | Änderung ΣG | 90-%-Intervall | Einzeln besser / schlechter | Urteil |", "|---|--:|--:|--:|---|"]
    for neu in ZIELE[1:]:
        ja, jn = ZIELE.index(gewaehlt), ZIELE.index(neu)
        rel, lo, hi = _boot(A["G"][:, ja], A["G"][:, jn], inst, rng)
        besser = int(np.sum(A["G"][:, jn] > A["G"][:, ja] * (1 + 1e-9)))
        schlechter = int(np.sum(A["G"][:, jn] < A["G"][:, ja] * (1 - 1e-9)))
        ersetzt = rel >= SCHWELLE_G and lo > 0
        zl.append(f"| {neu} gegen {gewaehlt} | {rel:+.1%} | [{lo:+.1%}; {hi:+.1%}] | {besser} / {schlechter} | "
                  f"{'ersetzt' if ersetzt else 'bleibt ' + gewaehlt} |")
        if ersetzt:
            gewaehlt = neu
    zl += ["", f"**Gewählte Zielvariable: {gewaehlt}.**", "",
           f"Prüfung: Master-Wiederaufbau größte relative Abweichung {lb_abw:.1e}."]
    (ordner / "ERGEBNIS.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    print("\n".join(zl))


# ---------------------------------------------------------------- Ablauf
def _pool(ordner: Path, auftraege, parallel: int, modul: str = "netz_sslp.ridge_zv") -> list[str]:
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    (ordner / "logs").mkdir(exist_ok=True)
    offen, laufend, fehler, t0 = list(auftraege), [], [], time.time()
    while offen or laufend:
        while offen and len(laufend) < parallel:
            n, args = offen.pop(0)
            log = open(ordner / "logs" / f"{n}.log", "w")
            laufend.append((subprocess.Popen([sys.executable, "-m", modul] + args, cwd=SSLP,
                                             stdout=log, stderr=subprocess.STDOUT, env=env), n, log))
        time.sleep(2)
        for p in [p for p in laufend if p[0].poll() is not None]:
            p[2].close()
            laufend.remove(p)
            if p[0].returncode != 0:
                fehler.append(p[1])
            print(f"{p[1]}: Rückgabe {p[0].returncode} nach {time.time() - t0:.0f} s", flush=True)
    return fehler


def alle(lauf1: Path | None, parallel: int, teile: int, je: int | None, label: str | None,
         fortsetzen: Path | None) -> None:
    if fortsetzen:
        ordner = fortsetzen.resolve()
        meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    else:
        lauf1 = lauf1.resolve()
        m1 = json.loads((lauf1 / "meta.json").read_text(encoding="utf-8"))
        if m1.get("je"):
            sys.exit("Lauf 1 ist eine Probe; A.ZV braucht den vollen Lauf 1")
        ordner = AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'_' + label if label else ''}"
        ordner.mkdir(parents=True)
        meta = dict(start=dt.datetime.now().isoformat(timespec="seconds"), lauf1=str(lauf1.relative_to(SSLP)),
                    instanzen=m1["instanzen"], je=je, teile=teile, modell=MODELL, ziele=list(ZIELE),
                    rechner=f"{platform.node()} ({platform.platform()})")
    teile = meta["teile"]

    def sichern():
        (ordner / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")

    sichern()
    t0 = time.time()
    inst = meta["instanzen"]
    if not all((ordner / "vorhersage" / z / f"{n}.npz").exists() for z in ZIELE for n in inst):
        meta["modelle"] = modelle(ordner, meta)
        sichern()
    fehler = _pool(ordner, [(f"bewertung_{n}_t{t}", ["bewerten", str(ordner), n, str(t), str(teile)])
                            for t in range(teile) for n in inst
                            if not (ordner / "bewertung" / f"{n}_t{t}.npz").exists()], parallel)
    meta["zeit_s"] = meta.get("zeit_s", 0.0) + time.time() - t0
    meta["fehler"] = fehler
    sichern()
    bericht(ordner)
    print(f"Lauf fertig: {ordner}" + (f" (Fehlschläge: {fehler})" if fehler else ""), flush=True)


def schaetzen(lauf1: Path) -> None:
    st = json.loads((lauf1 / "stichprobe.json").read_text(encoding="utf-8"))
    n = sum(len(v) for v in st.values())
    s_je = 0.5          # Lauf Mac 10.12.: Median 0,4 s je Vorhersage (1 MILP + 1 Master-LP)
    cpu = n * (len(ZIELE) + 1) * s_je
    print(f"{n} Stichprobenzustände × {len(ZIELE) + 1} Cuts (λ* und {len(ZIELE)} Vorhersagen) × etwa {s_je:.0f} s = "
          f"{cpu / 3600:.1f} CPU-h → Mac mit 8 Prozessen etwa {cpu / 3600 / 8 * 1.3 * 60:.0f} min, dazu Modelle "
          "etwa 1 min.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["alle", "bewerten", "bericht", "schaetzen"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--parallel", type=int, default=8)
    ap.add_argument("--teile", type=int, default=2)
    ap.add_argument("--je", type=int, default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--fortsetzen", type=Path, default=None)
    a = ap.parse_args()
    if a.modus == "alle":
        alle(Path(a.rest[0]) if a.rest else None, a.parallel, a.teile, a.je, a.label, a.fortsetzen)
    elif a.modus == "bewerten":
        bewerten(Path(a.rest[0]), a.rest[1], int(a.rest[2]), int(a.rest[3]))
    elif a.modus == "bericht":
        bericht(Path(a.rest[0]).resolve())
    else:
        schaetzen(Path(a.rest[0]).resolve())


if __name__ == "__main__":
    main()
