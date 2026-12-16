"""Nachtlauf 2 (16.12.2026, `netz_sslp/PLAN_NACHT2.md`): Welche Netzvariante ist auf 12 frischen Instanzen am besten?
Treiber in .venv-g10 (Gurobi); torch-Teile als Unterprozesse in der torch-Umgebung.

Schritte (aus BDD3/SSLP):
1. `vorbereiten [--daten <ordner mit daten.npz>]`: Laufordner `netz_sslp/nacht/<zeit>_N2`; Punkte, Skalen und Cache der
   MILP-Lösungen aus dem T-Lauf (keine neue Punktrechnung).
2. `ueberwacht <L> --torch-python <py>`: Netz 2 (szen) und Kontrolle ohne Attention (szen0), beide ohne E3, je 3 Saaten
   mit den neuen Regeln (`nacht2_torch.py`), dazu je die alte Regel als Bezug (T6). Abbruch durch die Höchstzahl statt
   durch Geduld (T3): diese Saat einmal mit doppelter Höchstzahl neu. Ergebnis `ueberwacht.json`; Startmodelle der
   λ-Köpfe (Netz 2 neu, Saat mit dem besten geglätteten Prüfmaß) in meta.json.
3. `koepfe <L> --torch-python <py>`: SU-A und U-B (τ 0,05) mit Nachschärfen wie im T-Lauf; Durchgang 1 (Faltung −1: Lernen
   auf 8, Prüfen auf PRUEF4) und Durchgang 2 (Faltung −2: alle 12) in denselben Runden. Runden je Kopf, bis das Prüfziel
   von Durchgang 1 steht: mindestens RUNDEN_MIN, Ende sobald das Rundenmittel über 2 Runden um weniger als 1 % steigt,
   höchstens RUNDEN_MAX (ohne Plateau einmal verlängert bis RUNDEN_VERL). Der Stand von Durchgang 2 nach derselben Runde
   ist das Endmodell. Ergebnis `koepfe.json`.
4. `modelle <L>`: Schranken T1–T7 (`TRAINING.md`, Lernkurven als SVG in `training/`), Endmodelle nach `online/`,
   `online/modelle.json` (Arme) und `online/befehl.txt` (Block O).
5. `befehl_s <O>`: Befehl für die dichten Stände (Block 3).
6. `bericht <O> [--s <S>] [--offen <analyse_offen.json>]`: Haupt- und Nebenvergleich mit Tests, Bezüge RLS und Lbb,
   beschreibende Stände; `<O>/ERGEBNIS_NACHT2.md`, `<O>/ergebnis_nacht2.json`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SSLP))

from netz_sslp import nacht_t as NT  # noqa: E402

T_LAUF = NT.NACHT / "20261216-005905_T"
NETZE = ("szen", "szen0")
SAATEN = (1, 2, 3)
KOEPFE = {"SU-A": "SU-A", "U-B": "U-B05"}             # Arm → Zelle (U-B: τ 0,05, Wahl in 2 von 3 Faltungen im T-Lauf)
EPOCHEN_KOPF = {"SU": 5, "U": 8, "SPU": 2}
RUNDEN_MIN, RUNDEN_MAX, RUNDEN_VERL, PLATEAU = 6, 14, 20, 0.01
T2_KOPF = {"U": 0.05, "SU": 0.01}      # T2 der Köpfe: U (Zufallsstart) +5 %, SU (Start = Netz 2, schon trainiert) +1 %
ALT_NETZ2 = "netz_sslp/netz13/20261213-150129_netz13/modelle/szen_ohne_e3_alle.npz"
KERN = "netz_sslp/netz13/20261213-150129_netz13/modelle/kern_alle.npz"
NETZ, RIDGE = "reih_zent_b0.05_netz_", "reih_zent_b0.05_ridge_"
NAMEN = {"szen": "Netz 2 neu", "szen_alt": "Netz 2 alt (E* = 3)", "szen0": "Netz 2 ohne Attention", "kern": "Kern-Ridge",
         "szen_SU-A": "SU-A", "szen_U-B": "U-B", "szen_U-B-N2": "Misch U-B → N2 (1 %)",
         "szen_U-B-N2u2": "Misch U-B → N2 (2 %)", "szen_U-B-N2u05": "Misch U-B → N2 (0,5 %)",
         "szen_SU-A-N2": "Misch SU-A → N2 (1 %)", "cl": "RLS (veröffentlicht)", "lg": "Lbb"}
SHIFT = 10.0


def _rel(p: Path) -> str:
    return p.resolve().relative_to(SSLP).as_posix()


def _kurz(arm: str) -> str:
    k = arm[len(NETZ):] if arm.startswith(NETZ) else arm[len(RIDGE):] if arm.startswith(RIDGE) else arm
    return NAMEN.get(k, k)


# ---------------------------------------------------------------- 1. vorbereiten
def vorbereiten(daten: Path | None, label: str) -> Path:
    if daten is None:
        daten = NT.NETZ13
    if not (daten / "daten.npz").exists():
        sys.exit(f"daten.npz fehlt in {daten}")
    jetzt = dt.datetime.now().astimezone()
    lauf = NT.NACHT / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
    for o in ("cache", "scharf", "modelle", "gpunkte", "bewertung", "online", "vorhersagen", "training"):
        (lauf / o).mkdir(parents=True, exist_ok=True)
    for f in ("punkte.npz", "sk.npy", "zeitprobe.json"):
        shutil.copyfile(T_LAUF / f, lauf / f)
    for f in (T_LAUF / "cache").glob("*.npz"):
        shutil.copyfile(f, lauf / "cache" / f.name)
    erste = json.loads((T_LAUF / "runden.jsonl").read_text(encoding="utf-8").splitlines()[0])
    NT._json(lauf / "meta.json", dict(
        start=jetzt.isoformat(timespec="seconds"), daten=str(daten.resolve()), befehl=" ".join(sys.argv),
        t_lauf=_rel(T_LAUF), tau=NT.TAU, kappa=NT.KAPPA, epochen=EPOCHEN_KOPF, koepfe=KOEPFE,
        nachschaerfen=int(erste["nachschaerfen_je_training"]), netze=NETZE, saaten=list(SAATEN)))
    print(f"{lauf}: Cache und Punkte aus {T_LAUF.name}", flush=True)
    return lauf


# ---------------------------------------------------------------- 2. überwacht
def _starte(py: str, lauf: Path, netz: str, rolle: str, saat: int, threads: int, max_ep: int, rauch: int,
            daten: str) -> subprocess.Popen:
    cmd = [py, "-m", "netz_sslp.nacht2_torch", str(lauf), netz, rolle, "--saat", str(saat), "--daten", daten,
           "--threads", str(threads), "--max", str(max_ep)] + (["--rauch", str(rauch)] if rauch else [])
    log = open(lauf / "modelle" / f"{netz}_{rolle}_s{saat}.log", "a", encoding="utf-8")
    return subprocess.Popen(cmd, cwd=SSLP, stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONUNBUFFERED="1"))


def _warten(procs: dict) -> None:
    fehler = {k: p.wait() for k, p in procs.items()}
    fehler = {k: v for k, v in fehler.items() if v}
    if fehler:
        raise RuntimeError(f"torch-Rückgaben ≠ 0: {fehler}")


def _beiseite(pfade: list[Path], marke: str) -> None:
    """Dateien eines verworfenen Versuchs umbenennen (nicht löschen)."""
    for p in pfade:
        if p.exists():
            p.replace(p.with_name(p.stem + f"_{marke}" + p.suffix))


def ueberwacht(lauf: Path, py: str, threads: int, max_ep: int, rauch: int = 0) -> dict:
    daten = NT._meta(lauf)["daten"]
    procs = {}
    for netz in NETZE:
        if not (lauf / "modelle" / f"{netz}_alt8.json").exists():
            procs[netz, "alt", 1] = _starte(py, lauf, netz, "alt", 1, threads, max_ep, rauch, daten)
        for s in SAATEN:
            if not (lauf / "modelle" / f"{netz}_12_s{s}.npz").exists():
                for rolle in ("pruef", "alle"):
                    procs[netz, rolle, s] = _starte(py, lauf, netz, rolle, s, threads, max_ep, rauch, daten)
    print(f"überwacht: {len(procs)} Prozesse", flush=True)
    _warten(procs)
    # T3: Abbruch durch die Höchstzahl → diese Saat einmal mit doppelter Höchstzahl
    neu = {}
    for netz in NETZE:
        for s in SAATEN:
            st = json.loads((lauf / "modelle" / f"{netz}_s{s}_stopp.json").read_text(encoding="utf-8"))
            if st["grund"] == "max" and st["max"] == max_ep:
                m = lauf / "modelle"
                _beiseite([m / f"{netz}_s{s}_stopp.json", m / f"{netz}_s{s}_pruef.jsonl", m / f"{netz}_s{s}_alle.jsonl",
                           m / f"{netz}_8_s{s}.npz", m / f"{netz}_12_s{s}.npz", m / f"{netz}_12_s{s}.json"], f"max{max_ep}")
                for rolle in ("pruef", "alle"):
                    neu[netz, rolle, s] = _starte(py, lauf, netz, rolle, s, threads, 2 * max_ep, rauch, daten)
    if neu:
        print(f"T3: {sorted({(k[0], k[2]) for k in neu})} mit Höchstzahl {2 * max_ep} neu", flush=True)
        _warten(neu)
    erg = pruefe_ueberwacht(lauf)
    m = NT._meta(lauf)
    b = erg["szen"]["wahl"]
    m["start"] = {"-1": _rel(lauf / "modelle" / f"szen_8_s{b}.npz"), "-2": _rel(lauf / "modelle" / f"szen_12_s{b}.npz")}
    NT._json(lauf / "meta.json", m)
    return erg


def pruefe_ueberwacht(lauf: Path) -> dict:
    from netz_sslp import netz13_np as N
    with np.load(Path(NT._meta(lauf)["daten"]) / "daten.npz") as z:
        F, grp, mm = z["F"], z["grp"], z["m"]
    aus = {}
    for netz in NETZE:
        saaten = {}
        for s in SAATEN:
            st = json.loads((lauf / "modelle" / f"{netz}_s{s}_stopp.json").read_text(encoding="utf-8"))
            e = st["e_stern"]
            saaten[s] = dict(e_stern=e, epochen=st["epochen"], grund=st["grund"], max=st["max"], val1=st["val"][0],
                             glatt_e=st["glatt_e_stern"], val_e=st["val_e_stern"], zug1=st["zug"][0],
                             zug_e=st["zug"][e - 1],
                             T1=e >= 15, T2=st["glatt_e_stern"] <= 0.95 * st["val"][0], T3=st["grund"] == "geduld",
                             T4=st["zug"][e - 1] <= 0.9 * st["zug"][0])
        b = min(SAATEN, key=lambda s: saaten[s]["glatt_e"])
        g = [saaten[s]["glatt_e"] for s in SAATEN]
        alt = json.loads((lauf / "modelle" / f"{netz}_alt8.json").read_text(encoding="utf-8"))
        W = N.laden(lauf / "modelle" / f"{netz}_12_s{b}.npz")
        P = np.load(lauf / "vorhersagen" / f"{netz}_12_s{b}.npz")["P"]
        sp = np.asarray(W["meta_spalten"], int)
        d = 0.0
        for gg in np.unique(grp)[::7]:
            ks = np.flatnonzero(grp == gg)
            m = int(mm[ks[0]])
            u = N.szen(W, F[ks][:, :m][:, :, sp].astype(float), attention=netz == "szen")
            d = max(d, float(np.abs(u - P[ks, :m]).max()))
        w = saaten[b]
        aus[netz] = dict(saaten=saaten, wahl=b, T5_spanne=(max(g) - min(g)) / min(g), T5=(max(g) - min(g)) / min(g) < 0.10,
                         alt_val=alt["val_pruef4"], alt_e_stern=alt["e_stern"], T6=w["val_e"] <= 1.05 * alt["val_pruef4"],
                         T7_abw=d, T7=d < 1e-4)
        aus[netz]["hart_ok"] = bool(w["T2"] and w["T3"] and w["T4"] and aus[netz]["T7"])
        print(f"{netz}: Saat {b}, E* {w['e_stern']}, geglättet {w['glatt_e']:.4f} (alt {alt['val_pruef4']:.4f}), "
              f"T1–T4 {[w[k] for k in ('T1', 'T2', 'T3', 'T4')]}, T5 {aus[netz]['T5']}, T6 {aus[netz]['T6']}, "
              f"T7 {d:.1e}", flush=True)
    NT._json(lauf / "ueberwacht.json", aus)
    return aus


# ---------------------------------------------------------------- 3. λ-Köpfe
def _rundenmittel(lauf: Path, zelle: str, f: int) -> list[float]:
    p = lauf / "modelle" / f"{NT._kenn(zelle, 'szen', f)}.jsonl"
    if not p.exists():
        return []
    return [float(np.mean(d["pruef_verlauf"][1:])) for d in map(json.loads, p.read_text(encoding="utf-8").splitlines())]


def plateau(m: list[float], r_min: int) -> bool:
    r = len(m)
    return r >= max(r_min, 3) and m[-1] - m[-3] < PLATEAU * abs(m[-3])


def koepfe(lauf: Path, py: str, prozesse: int, threads: int, r_min: int = RUNDEN_MIN, r_max: int = RUNDEN_MAX,
           r_verl: int = RUNDEN_VERL, epochen: int | None = None, scharf: int | None = None) -> dict:
    meta = NT._meta(lauf)
    if not meta.get("start"):
        sys.exit("erst `ueberwacht` (Startmodelle Netz 2 neu)")
    NT.EPOCHEN.update(EPOCHEN_KOPF)
    nsch = meta["nachschaerfen"] if scharf is None else scharf
    stand = lauf / "koepfe.json"
    st = json.loads(stand.read_text(encoding="utf-8")) if stand.exists() else {}
    for arm, zelle in KOEPFE.items():
        st.setdefault(arm, dict(zelle=zelle, fertig=False, grund=None, r_stern=None))
    r = 0
    while True:
        offen = [a for a in KOEPFE if not st[a]["fertig"]]
        if not offen:
            break
        r += 1
        aufg = [(KOEPFE[a], f, "szen", 0) for a in offen for f in (-1, -2)]
        NT.runden(lauf, py, aufg, [(epochen, nsch)] * r, prozesse, threads, "runden_n2.jsonl")
        for a in offen:
            m = _rundenmittel(lauf, KOEPFE[a], -1)
            grenze = r_verl if st[a].get("verlaengert") else r_max
            if plateau(m, r_min):
                st[a].update(fertig=True, grund="plateau", r_stern=len(m))
            elif len(m) >= grenze:
                if not st[a].get("verlaengert") and r_verl > r_max:
                    st[a]["verlaengert"] = True
                else:
                    st[a].update(fertig=True, grund="max", r_stern=len(m))
            st[a]["mittel"] = m
            st[a]["mittel_alle"] = _rundenmittel(lauf, KOEPFE[a], -2)
        NT._json(stand, st)
        print(f"Köpfe Runde {r}: " + ", ".join(f"{a} {st[a]['mittel'][-1]:.4f}" + (" fertig" if st[a]["fertig"] else "")
                                               for a in KOEPFE if st[a].get("mittel")), flush=True)
    return st


def pruefe_koepfe(lauf: Path) -> dict:
    from netz_sslp import netz13_np as N
    st = json.loads((lauf / "koepfe.json").read_text(encoding="utf-8"))
    with np.load(Path(NT._meta(lauf)["daten"]) / "daten.npz") as z:
        F, grp, mm = z["F"], z["grp"], z["m"]
    aus = {}
    for arm, zelle in KOEPFE.items():
        z = st[arm]
        erste = json.loads((lauf / "modelle" / f"{NT._kenn(zelle, 'szen', -1)}.jsonl").read_text(
            encoding="utf-8").splitlines()[0])
        v0, m = float(erste["pruef_verlauf"][0]), z["mittel"]
        # T7: numpy gegen torch an den Nachschärf-Vorschlägen der letzten Runde (gleiche Gruppen wie in torch)
        kenn = NT._kenn(zelle, "szen", -2)
        dateien = sorted((lauf / "scharf").glob(f"{kenn}_r*.npz"), key=lambda p: int(p.stem.rsplit("_r", 1)[1]))
        W = N.laden(lauf / "modelle" / f"{kenn}.npz")
        sp, umax = np.asarray(W["meta_spalten"], int), float(W["meta_umax"])
        d, n = 0.0, 0
        if dateien:
            S_ = np.load(dateien[-1])
            k, u = S_["k"], S_["u"]
            pos = {int(kk): a for a, kk in enumerate(k)}
            for g in np.unique(grp[k]):
                ks = k[grp[k] == g]
                mz = int(mm[ks[0]])
                un = np.clip(N.szen(W, F[ks][:, :mz][:, :, sp].astype(float), attention=True), -umax, umax)
                for kk, row in zip(ks, un):
                    d = max(d, float(np.abs(row - u[pos[int(kk)], :mz]).max()))
                    n += 1
        aus[arm] = dict(zelle=zelle, r_stern=z["r_stern"], grund=z["grund"], verlaengert=bool(z.get("verlaengert")),
                        v0=v0, m1=m[0], m_stern=m[-1], mittel=m, mittel_alle=z.get("mittel_alle"),
                        T1=z["r_stern"] >= RUNDEN_MIN, T2=m[-1] >= v0 + T2_KOPF[zelle[:2].rstrip("-")] * abs(v0),
                        T3=z["grund"] == "plateau",
                        T7_abw=d, T7_n=n, T7=n > 0 and d < 1e-4)
        aus[arm]["hart_ok"] = bool(aus[arm]["T2"] and aus[arm]["T7"])
    NT._json(lauf / "koepfe_pruefung.json", aus)
    return aus


# ---------------------------------------------------------------- 4. Endmodelle, Schranken, Arme
def _svg(kurven: dict[str, list[float]], titel: str, pfad: Path, marke: int | None = None) -> None:
    """Lernkurven als SVG (ohne matplotlib)."""
    B, H, R = 640, 300, 40
    werte = [v for k in kurven.values() for v in k if np.isfinite(v)]
    if not werte:
        return
    lo, hi = min(werte), max(werte)
    hi = hi if hi > lo else lo + 1.0
    n = max(len(k) for k in kurven.values())
    x = lambda i: R + (B - 2 * R) * (i / max(n - 1, 1))
    y = lambda v: H - R - (H - 2 * R) * (v - lo) / (hi - lo)
    farben = ["#1f6feb", "#d1242f", "#1a7f37", "#9a6700", "#8250df", "#57606a"]
    zl = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{B}" height="{H}" font-family="sans-serif" font-size="11">',
          f'<rect width="{B}" height="{H}" fill="white"/><text x="{R}" y="18">{titel}</text>',
          f'<line x1="{R}" y1="{H - R}" x2="{B - R}" y2="{H - R}" stroke="#888"/>',
          f'<line x1="{R}" y1="{R}" x2="{R}" y2="{H - R}" stroke="#888"/>',
          f'<text x="2" y="{R + 4}">{hi:.4g}</text><text x="2" y="{H - R}">{lo:.4g}</text>',
          f'<text x="{B - R - 30}" y="{H - R + 16}">{n}</text><text x="{R}" y="{H - R + 16}">1</text>']
    if marke:
        zl.append(f'<line x1="{x(marke - 1):.1f}" y1="{R}" x2="{x(marke - 1):.1f}" y2="{H - R}" stroke="#999" '
                  f'stroke-dasharray="4 3"/><text x="{x(marke - 1) + 3:.1f}" y="{R + 12}">E* {marke}</text>')
    for j, (name, k) in enumerate(kurven.items()):
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(k) if np.isfinite(v))
        zl.append(f'<polyline fill="none" stroke="{farben[j % 6]}" stroke-width="1.5" points="{pts}"/>')
        zl.append(f'<text x="{B - R - 150}" y="{R + 14 * j}" fill="{farben[j % 6]}">{name}</text>')
    pfad.write_text("\n".join(zl + ["</svg>"]), encoding="utf-8")


def modelle(lauf: Path) -> Path:
    U = json.loads((lauf / "ueberwacht.json").read_text(encoding="utf-8"))
    K = pruefe_koepfe(lauf)
    o = lauf / "online"
    notizen, arme = [], {}
    # überwachte Netze
    neu = {}
    for netz in NETZE:
        b = U[netz]["wahl"]
        ziel = o / f"{netz}_neu.npz"
        shutil.copyfile(lauf / "modelle" / f"{netz}_12_s{b}.npz", ziel)
        neu[netz] = ziel if U[netz]["hart_ok"] else None
        if not U[netz]["hart_ok"]:
            notizen.append(f"{NAMEN[netz]}: harte Schranke verfehlt → Arm entfällt")
    # λ-Köpfe: Durchgang 2; harte Schranke verfehlt → Durchgang 1 (Plan, Rückfall)
    kopf = {}
    for arm, zelle in KOEPFE.items():
        f = -2 if K[arm]["hart_ok"] else -1
        if f == -1:
            notizen.append(f"{arm}: harte Schranke verfehlt → Modell aus Durchgang 1")
        ziel = o / f"{arm}.npz"
        shutil.copyfile(lauf / "modelle" / f"{NT._kenn(zelle, 'szen', f)}.npz", ziel)
        kopf[arm] = ziel
    n2 = _rel(neu["szen"]) if neu["szen"] else ALT_NETZ2
    if not neu["szen"]:
        notizen.append("Mischformen: modell2 = Netz 2 alt (Netz 2 neu verfehlt eine harte Schranke)")
    if neu["szen"]:
        arme["szen"] = dict(modell=_rel(neu["szen"]))
    arme["szen_alt"] = dict(modell=ALT_NETZ2, netz_art="szen")
    if neu["szen0"]:
        arme["szen0"] = dict(modell=_rel(neu["szen0"]))
    arme["kern"] = dict(modell=KERN, ridge=True)
    arme["szen_SU-A"] = dict(modell=_rel(kopf["SU-A"]))
    arme["szen_U-B"] = dict(modell=_rel(kopf["U-B"]))
    for kenn, (quelle, u) in {"szen_U-B-N2": ("U-B", 1.0), "szen_U-B-N2u2": ("U-B", 2.0),
                              "szen_U-B-N2u05": ("U-B", 0.5), "szen_SU-A-N2": ("SU-A", 1.0)}.items():
        arme[kenn] = dict(modell=_rel(kopf[quelle]), modell2=n2, umschalt=u)
    NT._json(o / "modelle.json", arme)
    befehl = f"python -m gesamtzeit.lauf alle --stufe 7 --netz13 {_rel(lauf)} --pool-wirt 60"
    (o / "befehl.txt").write_text(befehl + "\n", encoding="utf-8")
    training_bericht(lauf, U, K, arme, notizen)
    print(befehl, flush=True)
    return o


def training_bericht(lauf: Path, U: dict, K: dict, arme: dict, notizen: list[str]) -> None:
    ja = lambda b: "ja" if b else "**nein**"
    zl = ["# Nachtlauf 2: Training und Schranken", "",
          f"Lauf `{lauf.name}`, {dt.datetime.now():%Y-%m-%d %H:%M}. Regeln `PLAN_NACHT2.md`, Abschnitt 4. Prüfmenge "
          "PRUEF4 = gen101, gen105, gen109, gen110 (je Größe eine), außerhalb der Lernmenge.", "",
          "Hart (Arm entfällt bzw. Rückfall): T2, T3, T4, T7. Berichtet: T1, T5, T6.", "",
          "## Überwachte Netze (Ziel λ*, Prüfmaß = MSE je Instanz gemittelt, kleiner ist besser)", "",
          "| Netz | Saat | E* | Epochen | Abbruch | Prüfmaß Ep. 1 | geglättet bei E* | Verlust Ep. 1 → E* | T1 E*≥15 | "
          "T2 −5 % | T3 Plateau | T4 Verlust −10 % |", "|---|--:|--:|--:|---|--:|--:|---|---|---|---|---|"]
    for netz in NETZE:
        for s, w in U[netz]["saaten"].items():
            zl.append(f"| {NAMEN[netz]}{' (gewählt)' if int(s) == U[netz]['wahl'] else ''} | {s} | {w['e_stern']} | "
                      f"{w['epochen']} | {w['grund']} (max {w['max']}) | {w['val1']:.4f} | {w['glatt_e']:.4f} | "
                      f"{w['zug1']:.4f} → {w['zug_e']:.4f} | {ja(w['T1'])} | {ja(w['T2'])} | {ja(w['T3'])} | {ja(w['T4'])} |")
    zl += ["", "| Netz | T5 Saatenspanne | T6 neu / alte Regel (Prüfmaß PRUEF4) | alte Regel E* | T7 numpy–torch | hart ok |",
           "|---|--:|--:|--:|--:|---|"]
    for netz in NETZE:
        u = U[netz]
        w = u["saaten"][str(u["wahl"])] if str(u["wahl"]) in u["saaten"] else u["saaten"][u["wahl"]]
        zl.append(f"| {NAMEN[netz]} | {100 * u['T5_spanne']:.1f} % ({ja(u['T5'])}) | {w['val_e'] / u['alt_val']:.3f} "
                  f"({ja(u['T6'])}) | {u['alt_e_stern']} | {u['T7_abw']:.1e} ({ja(u['T7'])}) | {ja(u['hart_ok'])} |")
    zl += ["", "## λ-Köpfe (Prüfziel = Höhe auf PRUEF4, größer ist besser; Rundenmittel über die Epochen)", "",
           "| Kopf | Zelle | R* | Abbruch | vor Training | Runde 1 | Runde R* | T1 R*≥6 | T2 (U +5 %, SU +1 %) | T3 Plateau | "
           "T7 numpy–torch | hart ok |", "|---|---|--:|---|--:|--:|--:|---|---|---|--:|---|"]
    for arm, k in K.items():
        zl.append(f"| {arm} | {k['zelle']} | {k['r_stern']} | {k['grund']}{' (verlängert)' if k['verlaengert'] else ''} | "
                  f"{k['v0']:.4f} | {k['m1']:.4f} | {k['m_stern']:.4f} | {ja(k['T1'])} | {ja(k['T2'])} | {ja(k['T3'])} | "
                  f"{k['T7_abw']:.1e} (n {k['T7_n']}, {ja(k['T7'])}) | {ja(k['hart_ok'])} |")
    zl += ["", "Rundenmittel je Kopf (Durchgang 1 / Durchgang 2, Durchgang 2 in der Stichprobe):", ""]
    for arm, k in K.items():
        zl.append(f"- {arm}: " + " ".join(f"{v:.3f}" for v in k["mittel"]) + " / "
                  + " ".join(f"{v:.3f}" for v in (k["mittel_alle"] or [])))
    zl += ["", "## Arme für Block O", "", "| Arm | Modell | modell2 | Übergabe |", "|---|---|---|--:|"]
    for kenn, e in arme.items():
        zl.append(f"| {NAMEN.get(kenn, kenn)} | `{e['modell']}` | {('`' + e['modell2'] + '`') if e.get('modell2') else '–'} | "
                  f"{e.get('umschalt', '–')} |")
    zl += ["", "Dazu RLS (veröffentlicht) und Lbb.", ""]
    zl += (["## Vermerke", ""] + [f"- {n}" for n in notizen] + [""]) if notizen else []
    zl += ["## Lernkurven", "", "SVG in `training/`: je Netz und Saat Prüfmaß (roh, geglättet) und Trainingsverlust, "
           "senkrechte Linie bei E*; je Kopf die Rundenmittel.", ""]
    for netz in NETZE:
        for s in SAATEN:
            st = json.loads((lauf / "modelle" / f"{netz}_s{s}_stopp.json").read_text(encoding="utf-8"))
            _svg({"Prüfmaß": st["val"], "geglättet": st["glatt"]}, f"{NAMEN[netz]} Saat {s}: Prüfmaß",
                 lauf / "training" / f"{netz}_s{s}_pruef.svg", st["e_stern"])
            _svg({"Trainingsverlust": st["zug"]}, f"{NAMEN[netz]} Saat {s}: Trainingsverlust",
                 lauf / "training" / f"{netz}_s{s}_verlust.svg", st["e_stern"])
            zl.append(f"- {NAMEN[netz]} Saat {s}: Prüfmaß alle 5 Epochen "
                      + " ".join(f"{v:.4f}" for v in st["glatt"][4::5]))
    for arm, k in K.items():
        _svg({"Durchgang 1": k["mittel"], "Durchgang 2": k["mittel_alle"] or []}, f"{arm}: Prüfziel je Runde",
             lauf / "training" / f"{arm}.svg", k["r_stern"])
    (lauf / "TRAINING.md").write_text("\n".join(zl) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- 5. Befehl dichte Stände
def befehl_s(o_lauf: Path) -> str:
    meta = json.loads((o_lauf / "meta.json").read_text(encoding="utf-8"))
    arme = [a for a in meta["arme"] if a not in ("cl", "lg")]
    diag = [a for a in arme if a.endswith(("_szen", "_szen0", "_szen_U-B", "_szen_U-B-N2"))]
    u = [f"u{g:g}k{k}" for g in (0.1, 0.15, 0.25, 0.35, 0.5) for k in (1, 2, 3)]
    b = (f"python -m gesamtzeit.switch_staende alle {_rel(o_lauf)} --arme {','.join(arme)} "
         f"--ziele {','.join(['0.1', '0.15', '0.25', '0.35', '0.5', 'paper'] + u)} --t-ref-arme {','.join(arme)} --t-ref-ziel paper "
         f"--diagnose L0.75,L1 --diagnose-arme {','.join(diag)} --diagnose-limit 1800 --pool 60 --label nacht2_S")
    print(b)
    return b


# ---------------------------------------------------------------- 6. Bericht
def sgm(w) -> float:
    w = np.asarray(list(w), float)
    return float(np.exp(np.mean(np.log(w + SHIFT))) - SHIFT)


def wilcoxon_p(d: np.ndarray, seite: str = "beide") -> float:
    """Exakter Wilcoxon-Vorzeichen-Rang-Test (Nullen weg, Durchschnittsränge). seite: „beide“ oder „groesser“
    (H1: d > 0)."""
    d = np.asarray([v for v in d if abs(v) > 1e-12], float)
    n = len(d)
    if n == 0:
        return 1.0
    a = np.abs(d)
    r = np.empty(n)
    o = np.argsort(a)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(a[o[j + 1]] - a[o[i]]) < 1e-12:
            j += 1
        r[o[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    w = r[d > 0].sum()
    alle = ((np.arange(2 ** n)[:, None] >> np.arange(n)[None, :]) & 1) @ r
    if seite == "groesser":
        return float(np.mean(alle >= w - 1e-9))
    mitte = r.sum() / 2
    return float(min(1.0, np.mean(np.abs(alle - mitte) >= abs(w - mitte) - 1e-9)))


def vorzeichen_p(d: np.ndarray, seite: str = "beide") -> float:
    from math import comb
    d = np.asarray([v for v in d if abs(v) > 1e-12])
    n, k = len(d), int((d > 0).sum())
    if n == 0:
        return 1.0
    p_ge = sum(comb(n, j) for j in range(k, n + 1)) / 2 ** n
    if seite == "groesser":
        return float(p_ge)
    p_le = sum(comb(n, j) for j in range(0, k + 1)) / 2 ** n
    return float(min(1.0, 2 * min(p_ge, p_le)))


def bootstrap(a, b, n: int = 10000) -> tuple[float, float]:
    a, b = np.asarray(a, float), np.asarray(b, float)
    rng = np.random.default_rng(1)
    q = []
    for _ in range(n):
        k = rng.integers(0, len(a), len(a))
        q.append((sgm(a[k]) + SHIFT) / (sgm(b[k]) + SHIFT))
    return float(np.quantile(q, 0.025)), float(np.quantile(q, 0.975))


def holm(p: dict) -> dict:
    k = sorted(p, key=p.get)
    m, aus, lauf_max = len(k), {}, 0.0
    for i, x in enumerate(k):
        lauf_max = max(lauf_max, min(1.0, (m - i) * p[x]))
        aus[x] = lauf_max
    return aus


LIMIT = 3600.0                         # B&C-Limit des O-Laufs (bericht setzt es aus meta.json)


def intervall(staende: list[dict], ziel, kappe: float) -> tuple[float, float, str]:
    """(unten, oben, Art) der Gesamtzeit am Stand `ziel`; nicht gelöst: [Wirt + Limit, Kappe]."""
    s = next((x for x in staende if str(ziel) in [str(z) for z in x["ziele"]]), None)
    if s is None:
        return kappe, kappe, "fehlt"
    if s.get("optimal"):
        t = s["zeit"] + s["zeit_bnc"]
        return t, t, "ok"
    return min(kappe, s["zeit"] + LIMIT), kappe, "zensiert"


def neben_ziel(arm: str, meta: dict):
    if arm == "lg":
        return "ende"
    z = meta["ziele"][arm]
    return next((g for g in z if g != "paper"), "paper")


def bericht(o_lauf: Path, s_lauf: Path | None, offen: Path | None) -> str:
    from gesamtzeit.lauf import laden_lauf
    D, meta = laden_lauf(o_lauf)
    global LIMIT
    namen, arme = meta["instanzen"], meta["arme"]
    kappe, LIMIT = meta["zeitlimit"] + meta["bnc_limit"], float(meta["bnc_limit"])
    netz_arme = [a for a in arme if a not in ("cl", "lg")]
    erg = dict(lauf=o_lauf.name, instanzen=namen, kappe=kappe)
    zl = [f"# Nachtlauf 2: Ergebnis auf 12 frischen Instanzen", "",
          f"O-Lauf `{o_lauf.name}`" + (f", dichte Stände `{s_lauf.name}`" if s_lauf else "") +
          f", {dt.datetime.now():%Y-%m-%d %H:%M}. Plan `netz_sslp/PLAN_NACHT2.md` (Regeln vorab). Gesamtzeit = Wirtsuhr am "
          f"Stand + B&C; nicht gelöst als Intervall [Wirt + Limit, {kappe:.0f} s]. SGM mit Shift {SHIFT:g} s.", ""]
    # Prüfungen
    rc = {k: v for k, v in meta.get("rueckgaben", {}).items() if v}
    zs_abw = []
    for n in namen:
        w = [s["bnc_wert"] for a in arme for s in D[a, n]["staende"] if s.get("optimal") and s.get("bnc_wert") is not None]
        if w:
            zs_abw.append((max(w) - min(w)) / max(1.0, abs(np.median(w))))
    ueb = {}
    for a in netz_arme:
        for n in namen:
            f = o_lauf / a / n / "staende.json"
            if f.exists():
                sj = json.loads(f.read_text(encoding="utf-8"))
                if "uebergabe" in sj and any("u0.25k2" in map(str, s["ziele"]) for s in sj["staende"]):
                    ueb.setdefault(a, []).append((n, sj["uebergabe"], sj))
    zl += ["## Prüfungen", "",
           f"- Rückgaben ≠ 0: {len(rc)} {('(' + ', '.join(list(rc)[:5]) + ')') if rc else ''}",
           f"- z*-Übereinstimmung über alle Arme: größte relative Abweichung {max(zs_abw) if zs_abw else float('nan'):.1e}"
           f" ({len(zs_abw)}/{len(namen)} Instanzen mit gelöstem Stand)"]
    for a, liste in ueb.items():
        ohne = [n for n, u, _ in liste if u is None]
        kurz = []
        for n, u, sj in liste:
            p_paper = next((s["phase"] for s in sj["staende"] if "paper" in map(str, s["ziele"])), None)
            ph = len(sj["phasen"])
            pp = p_paper if p_paper is not None else ph
            if u is not None and pp - u < 2:
                kurz.append(n)
        zl.append(f"- {_kurz(a)}: Übergabe in {len(liste) - len(ohne)}/{len(liste)} Instanzen"
                  + (f" (ohne: {', '.join(x.split('_')[0] for x in ohne)} → dort wie reiner Kopf)" if ohne else "")
                  + (f"; Paper-Stand < 2 Netz-2-Phasen nach der Übergabe: {', '.join(x.split('_')[0] for x in kurz)}"
                     if kurz else ""))
    zl.append("")

    def vergleich(titel: str, ziele: dict, haupt: bool) -> dict:
        nonlocal zl
        I = {a: [intervall(D[a, n]["staende"], ziele[a], kappe) for n in namen] for a in ziele}
        unten = {a: [x[0] for x in I[a]] for a in I}
        oben = {a: [x[1] for x in I[a]] for a in I}
        sg = {a: (sgm(unten[a]), sgm(oben[a])) for a in I}
        kand = [a for a in I if a not in ("cl", "lg")]
        best = min(kand, key=lambda a: (sg[a][1], sg[a][0]))
        p_w = {a: wilcoxon_p(np.log(np.array(unten[a]) + SHIFT) - np.log(np.array(oben[best]) + SHIFT), "groesser")
               for a in kand if a != best}
        p_h = holm(p_w)
        aus = dict(best=best, arme={})
        zl.extend([f"## {titel}", "",
                   f"Bester Arm (kleinstes SGM, streng = obere Intervallgrenze): **{_kurz(best)}**. Ausschluss nur, wenn "
                   "ein Arm auch günstig gerechnet (Arm unten, bester Arm oben) signifikant langsamer ist: exakter "
                   "Wilcoxon einseitig auf log(t + 10), Holm über die Arme, α = 0,05; Vorzeichentest und Bootstrap "
                   "(95 %) des SGM-Verhältnisses (streng: Arm oben / bester unten) dazu.", "",
                   "| Arm | Stand | SGM (s) unten / oben | zensiert | / bester (streng) | 95 %-Intervall | schneller als bester | "
                   "p Wilcoxon (Holm) | p Vorzeichen | Status |",
                   "|---|---|--:|--:|--:|---|--:|--:|--:|---|"])
        for a in sorted(I, key=lambda a: sg[a][1]):
            zens = sum(x[2] != "ok" for x in I[a])
            if a == best or a in ("cl", "lg"):
                q = (sgm(oben[a]) + SHIFT) / (sgm(unten[best]) + SHIFT) if a != best else 1.0
                ci = bootstrap(oben[a], unten[best]) if a != best else (1.0, 1.0)
                status = "bester" if a == best else "Bezug"
                zl.append(f"| {_kurz(a)} | {ziele[a]} | {sg[a][0]:.0f} / {sg[a][1]:.0f} | {zens} | {q:.3f} | "
                          f"[{ci[0]:.2f}; {ci[1]:.2f}] | – | – | – | {status} |")
                aus["arme"][a] = dict(stand=str(ziele[a]), sgm=sg[a], zensiert=zens, status=status, q=q)
                continue
            q = (sgm(oben[a]) + SHIFT) / (sgm(unten[best]) + SHIFT)
            ci = bootstrap(oben[a], unten[best])
            sn = sum(x < y for x, y in zip(oben[a], unten[best]))
            d = np.log(np.array(unten[a]) + SHIFT) - np.log(np.array(oben[best]) + SHIFT)
            pv = vorzeichen_p(d, "groesser")
            status = "ausgeschlossen" if p_h[a] < 0.05 else "Kandidat"
            zl.append(f"| {_kurz(a)} | {ziele[a]} | {sg[a][0]:.0f} / {sg[a][1]:.0f} | {zens} | {q:.3f} | "
                      f"[{ci[0]:.2f}; {ci[1]:.2f}] | {sn}/{len(namen)} | {p_w[a]:.3f} ({p_h[a]:.3f}) | {pv:.3f} | {status} |")
            aus["arme"][a] = dict(stand=str(ziele[a]), sgm=sg[a], zensiert=zens, q=q, ci=ci, schneller=sn, p=p_w[a],
                                  p_holm=p_h[a], p_vz=pv, status=status)
        # Bezüge
        zl += ["", "Gegen die Bezüge (streng: Arm oben / Bezug unten; Wilcoxon zweiseitig):", "",
               "| Arm | / RLS | schneller | p | / Lbb | schneller | p |", "|---|--:|--:|--:|--:|--:|--:|"]
        for a in kand:
            zeile = f"| {_kurz(a)} |"
            for ref in ("cl", "lg"):
                if ref not in I:
                    zeile += " – | – | – |"
                    continue
                q = (sgm(oben[a]) + SHIFT) / (sgm(unten[ref]) + SHIFT)
                sn = sum(x < y for x, y in zip(oben[a], unten[ref]))
                p = wilcoxon_p(np.log(np.array(oben[a]) + SHIFT) - np.log(np.array(unten[ref]) + SHIFT))
                zeile += f" {q:.3f} | {sn}/{len(namen)} | {p:.3f} |"
                aus["arme"][a][f"zu_{ref}"] = dict(q=q, schneller=sn, p=p)
            zl.append(zeile)
        zl.append("")
        # Zusammensetzung
        zl += ["Zusammensetzung (Median je Arm): Wirtsuhr am Stand, B&C, Phase des Stands.", "",
               "| Arm | Wirt (s) | B&C (s) | Phase |", "|---|--:|--:|--:|"]
        for a in sorted(I, key=lambda a: sg[a][1]):
            st = [next((s for s in D[a, n]["staende"] if str(ziele[a]) in map(str, s["ziele"])), None) for n in namen]
            w = [s["zeit"] for s in st if s]
            b = [s["zeit_bnc"] for s in st if s and s.get("zeit_bnc") is not None]
            ph = [s["phase"] for s in st if s and s.get("phase")]
            zl.append(f"| {_kurz(a)} | {np.median(w):.0f} | {np.median(b) if b else float('nan'):.0f} | "
                      f"{np.median(ph) if ph else float('nan'):.0f} |")
        zl.append("")
        aus["kandidaten"] = [best] + [a for a in kand if a != best and aus["arme"][a]["status"] == "Kandidat"]
        zl.append("**Nicht signifikant schlechter als der beste Arm:** "
                  + ", ".join(_kurz(a) for a in aus["kandidaten"]) + ".")
        zl.append("")
        return aus

    erg["haupt"] = vergleich("Hauptvergleich: Paper-Regel (C&L) für alle Arme", {a: "paper" for a in arme}, True)
    erg["neben"] = vergleich("Nebenvergleich: KP 0,25 % (Mischformen nach der Übergabe, k = 2); Lbb wie veröffentlicht",
                             {a: neben_ziel(a, meta) for a in arme}, False)
    if erg["haupt"]["best"] != erg["neben"]["best"]:
        zl += [f"Haupt- und Nebenvergleich wählen verschiedene beste Arme ({_kurz(erg['haupt']['best'])} / "
               f"{_kurz(erg['neben']['best'])}); vorab festgelegt: der Hauptvergleich gilt.", ""]
    # Zuschreibungen (beschreibend, Hauptvergleich)
    zl += ["## Zuschreibungen (Hauptvergleich, beschreibend)", "", "| Vergleich | SGM-Verhältnis | schneller | p (zweiseitig) |",
           "|---|--:|--:|--:|"]
    for t, a, b in (("Training neu / alt (Netz 2)", "szen", "szen_alt"), ("Attention: ohne / mit", "szen0", "szen")):
        A, B = NETZ + a, NETZ + b
        if A in arme and B in arme:
            ta = [intervall(D[A, n]["staende"], "paper", kappe)[0] for n in namen]
            tb = [intervall(D[B, n]["staende"], "paper", kappe)[0] for n in namen]
            q = (sgm(ta) + SHIFT) / (sgm(tb) + SHIFT)
            p = wilcoxon_p(np.log(np.array(ta) + SHIFT) - np.log(np.array(tb) + SHIFT))
            zl.append(f"| {t} | {q:.3f} | {sum(x < y for x, y in zip(ta, tb))}/{len(namen)} | {p:.3f} |")
    zl.append("")
    # dichte Stände
    if s_lauf is not None:
        from gesamtzeit.switch_staende import ergebnisse
        from netz_sslp.nacht_bnc import intervalle
        DS, ms = ergebnisse(s_lauf.resolve())
        k2 = ms["kappe"]
        ziele_s = [z for z in ms["ziele"]]
        zl += ["## Dichte Stände (beschreibend; Regelwahl im Nachhinein auf denselben Instanzen)", "",
               "| Arm | beste Regel unten | SGM | beste Regel oben | SGM | Paper (O) |", "|---|---|--:|---|--:|--:|"]
        misch = {a for a in arme if "u0.25k2" in map(str, meta["ziele"].get(a, []))}
        for a in ms["arme"]:
            best_u, best_o = None, None
            for z in ziele_s:
                if isinstance(z, str) and (z.startswith("L") or (z.startswith("u") and a not in misch)):
                    continue
                try:
                    iv = [intervalle(DS[a, n], z, k2) for n in ms["instanzen"]]
                except RuntimeError:
                    continue
                su, so = sgm([x[0] for x in iv]), sgm([x[1] for x in iv])
                best_u = min(best_u or (z, su), (z, su), key=lambda t: t[1])
                best_o = min(best_o or (z, so), (z, so), key=lambda t: t[1])
            pa = erg["haupt"]["arme"].get(a, {}).get("sgm", (float("nan"),))[0]
            if best_u:
                zl.append(f"| {_kurz(a)} | {best_u[0]} | {best_u[1]:.0f} | {best_o[0]} | {best_o[1]:.0f} | {pa:.0f} |")
        zl.append("")
        diag = [(a, z) for a in ms.get("diagnose_arme", []) for z in ms.get("diagnose", [])]
        if diag:
            zl += ["B&C bei gleicher Lücke (Diagnose, festes Limit):", "", "| Stand | Arm | gelöst | Median B&C (s) |",
                   "|---|---|--:|--:|"]
            for z in ms["diagnose"]:
                for a in ms["diagnose_arme"]:
                    st = [next((s for s in DS[a, n]["staende"] if z in s["ziele"]), None) for n in ms["instanzen"]]
                    gel = [s for s in st if s and s.get("optimal")]
                    b = [s["zeit_bnc"] for s in st if s and s.get("zeit_bnc") is not None]
                    zl.append(f"| {z} | {_kurz(a)} | {len(gel)}/{len(st)} | {np.median(b) if b else float('nan'):.0f} |")
            zl.append("")
    # offene Punkte
    if offen is not None and offen.exists():
        E = json.loads(offen.read_text(encoding="utf-8"))
        zl += ["## Offene ganzzahlige Punkte am Stand (Median über die Instanzen; „+“ = Pool-Kappe erreicht)", "",
               "| Arm | Stand | offen (Median) | gekappt |", "|---|---|--:|--:|"]
        for a in arme:
            for st in ("paper", "0.25", "u0.25k2"):
                w = [e["staende"][st] for e in E if e["arm"] == a and st in e["staende"]]
                if w:
                    zl.append(f"| {_kurz(a)} | {st} | {np.median([x['offen'] for x in w]):.0f} | "
                              f"{sum(x['gekappt'] for x in w)}/{len(w)} |")
        zl.append("")
    text = "\n".join(zl) + "\n"
    (o_lauf / "ERGEBNIS_NACHT2.md").write_text(text, encoding="utf-8")
    NT._json(o_lauf / "ergebnis_nacht2.json", erg)
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["vorbereiten", "ueberwacht", "koepfe", "modelle", "befehl_s", "bericht"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--daten", type=Path, default=None)
    ap.add_argument("--label", default="N2")
    ap.add_argument("--torch-python", default=None)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--prozesse", type=int, default=56)
    ap.add_argument("--max", type=int, default=100, help="Höchstzahl Epochen (überwacht)")
    ap.add_argument("--s", type=Path, default=None)
    ap.add_argument("--offen", type=Path, default=None)
    ap.add_argument("--rauch", type=int, default=0, help="nur Rauchtest: kurze Epochen/Runden")
    ap.add_argument("--saaten", default=None, help="nur Rauchtest: Saaten, z. B. 1 (Vorgabe 1,2,3; sonst aus meta.json)")
    a = ap.parse_args()
    global SAATEN
    if a.saaten:
        SAATEN = tuple(int(s) for s in a.saaten.split(","))
    elif a.lauf is not None and (a.lauf / "meta.json").exists():
        SAATEN = tuple(json.loads((a.lauf / "meta.json").read_text(encoding="utf-8")).get("saaten", SAATEN))
    if a.was == "vorbereiten":
        return vorbereiten(a.daten, a.label)
    lauf = a.lauf.resolve()
    py = os.path.abspath(a.torch_python) if a.torch_python else None
    if a.was == "ueberwacht":
        return ueberwacht(lauf, py, a.threads, a.max, a.rauch)
    if a.was == "koepfe":
        if a.rauch:
            return koepfe(lauf, py, a.prozesse, a.threads, r_min=2, r_max=2, r_verl=3, epochen=1, scharf=20)
        return koepfe(lauf, py, a.prozesse, a.threads)
    if a.was == "modelle":
        return modelle(lauf)
    if a.was == "befehl_s":
        return befehl_s(lauf)
    if a.was == "bericht":
        print(bericht(lauf, a.s.resolve() if a.s else None, a.offen))


if __name__ == "__main__":
    main()
