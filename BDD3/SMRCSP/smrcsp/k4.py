"""Prüfregel [K4] für SMRCSP (Paket C, S3): der Nachbau `smrcsp.wirt.rls` folgt dem C&L-Original `lbc` bitgleich.

Wie `snip_wirt.k4`: je Instanz C&L-Original (`cl_klasse.lauf`, method 4 mit B&C) und Nachbau mit demselben Limit, auf
demselben Rechner, Gurobi 10, 1 Thread. Verglichen werden LB, Cuts gesamt und Unterprobleme je RstrMIP-Runde
(`*_IterRstrLag_*.txt`) bis zur letzten Runde, die beide abgeschlossen haben, und der B&C-Wert (bis 1e-6 relativ;
der Baum selbst ist nicht Teil von [K4]). LB als float gleich (C&L schreibt `str(float)`, verlustfrei).

Urteil (vorab festgelegt): bestanden, wenn je Instanz mindestens eine gemeinsame Runde besteht, alle gemeinsamen
bitgleich sind und die B&C-Werte passen. Zeile `URTEIL k4 bestanden=… …` am Ende.
B&C-Werte werden nur verglichen, wenn beide Bäume gelöst sind (MIPGap 1e-4; Original: (ObjVal − ObjBnd)/|ObjVal|
aus `*_BnC.txt`). Am Zeitlimit ist ObjVal beim Original der beste Punkt, beim Nachbau der Masterwert: nicht
vergleichbar (Korrektur 23.12.2026 nach dem Zeitvergleich auf s1004, wo das alte Urteil grundlos „nein“ ergab).
Je Runde wird zusätzlich die Uhr beider Seiten mitgeschrieben (`zeit_original`, `zeit_nachbau`).

Aufrufe (aus BDD3/SMRCSP, Python aus ../SSLP/.venv-g10):
  python -m smrcsp.k4 --aus <ordner> [--klasse 10 20 10 100] [--saaten 2001 2002] [--zeit 600]
  python -m smrcsp.k4 --aus <ordner> --lokal                  # Kleinstinstanzen, Sekunden
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

from smrcsp import cl_klasse, wirt
from smrcsp.auftrag import LBC
from smrcsp.daten import erzeugen

LOKAL = [((5, 5, 10, 10), 1), ((5, 5, 10, 10), 2), ((4, 6, 8, 8), 3)]


def _zeilen(datei: Path) -> list[list[str]]:
    return [z.rstrip("\n").split("\t") for z in datei.read_text().splitlines() if z.strip()]


def original(I, job: Path, zeit: float) -> dict:
    """C&L lbc im Jobordner (Results/, gurobi.env mit Threads 1) rechnen und lesen."""
    (job / "Results").mkdir(parents=True, exist_ok=True)
    (job / "gurobi.env").write_text("Threads 1\n")
    pfad = job / f"{I.name}.json"
    I.speichern(pfad)
    alt = os.getcwd()
    os.chdir(job)
    try:
        t0 = time.time()
        cl_klasse.lauf(pfad, tTotalLimit=zeit, **LBC)
        dauer = time.time() - t0
    finally:
        os.chdir(alt)
    return dict(zeit=dauer, **lesen(job))


def lesen(job: Path) -> dict:
    """RstrMIP-Runden (LB, Cuts, Unterprobleme, Zeit) und B&C-Wert aus `Results/*_BnC.txt` des C&L-Laufs."""
    erg: dict = {}
    for d in (job / "Results").glob("*_BnC.txt"):
        zeilen = _zeilen(d)
        erg["runden"] = [(float(z[2]), int(z[15]), int(z[16]), float(z[1])) for z in zeilen if z[0].isdigit()]
        w = [(float(z[0].split(":")[1]), float(z[1].split(":")[1])) for z in zeilen if z[0].startswith("ObjVal")]
        erg["bnc_wert"] = w[-1][0] if w else None
        erg["bnc_optimal"] = bool(w) and w[-1][0] - w[-1][1] <= 1e-4 * max(abs(w[-1][0]), 1e-10) + 1e-9
    return erg


def nachbau(I, aus: Path, zeit: float) -> dict:
    aus.mkdir(parents=True, exist_ok=True)
    r = wirt.rls(wirt.InstanzSMR.aus(I), zeit=zeit)
    return dict(runden=[(v["lb"], v["n_cuts"], v["n_unter"], v["zeit"]) for v in r["verlauf"]], abbruch=r["abbruch"],
                bnc_wert=r["bnc"]["wert"], bnc_optimal=bool(r["bnc"]["optimal"]), ub_exakt=r["bnc"]["ub_exakt"],
                zeit=r["gesamtzeit"])


def vergleichen(orig: dict, nach: dict, zeit: float) -> dict:
    a = [tuple(r[:3]) for r in orig.get("runden", [])]
    b = [tuple(r[:3]) for r in nach["runden"]]
    if nach.get("abbruch") == "zeit" and b:          # letzte Runde am Limit nicht vergleichbar
        b = b[:-1]
    if orig.get("runden") and orig["runden"][-1][3] >= zeit - 1:
        a = a[:-1]
    n = min(len(a), len(b))
    out = dict(ok=n > 0, gemeinsam=n, n_original=len(a), n_nachbau=len(b), erste_abweichung=None)
    for i in range(n):
        if a[i] != b[i]:
            out["ok"] = False
            out["erste_abweichung"] = dict(runde=i + 1, original=a[i], nachbau=b[i])
            break
    out["zeit_original"] = [r[3] for r in orig.get("runden", [])[:n]]
    out["zeit_nachbau"] = [r[3] for r in nach["runden"][:n]]
    w_o, w_n = orig.get("bnc_wert"), nach.get("bnc_wert")
    beide = bool(orig.get("bnc_optimal")) and bool(nach.get("bnc_optimal"))
    out["bnc"] = dict(original=w_o, nachbau=w_n, verglichen=beide)
    if beide and abs(w_o - w_n) > 1e-6 * max(abs(w_o), 1e-10):
        out["ok"] = False
    return out


def urteil_zeile(ergebnisse: dict) -> str:
    ok = bool(ergebnisse) and all(e["ok"] for e in ergebnisse.values())
    teile = " ".join(f"{k}={'ja' if e['ok'] else 'nein'}({e['gemeinsam']})" for k, e in sorted(ergebnisse.items()))
    return f"URTEIL k4 bestanden={'ja' if ok else 'nein'} {teile}"


def pruefen(paare: list, aus: Path, zeit: float) -> dict:
    erg = {}
    for kl, saat in paare:
        I = erzeugen(*kl, saat=saat, K=3)
        o = original(I, aus / I.name / "original", zeit)
        n = nachbau(I, aus / I.name / "nachbau", zeit)
        erg[I.name] = vergleichen(o, n, zeit)
        (aus / I.name / "k4.json").write_text(json.dumps(dict(original=o, nachbau=n, vergleich=erg[I.name]),
                                                         indent=1, default=float))
        print(I.name, json.dumps(erg[I.name], default=float), flush=True)
    (aus / "k4.json").write_text(json.dumps(erg, indent=1, default=float))
    return erg


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aus", type=Path, required=True)
    ap.add_argument("--klasse", type=int, nargs=4, default=[10, 20, 10, 100])
    ap.add_argument("--saaten", type=int, nargs="+", default=[2001, 2002])
    ap.add_argument("--zeit", type=float, default=600.0)
    ap.add_argument("--lokal", action="store_true")
    a = ap.parse_args()
    paare = LOKAL if a.lokal else [(tuple(a.klasse), s) for s in a.saaten]
    erg = pruefen(paare, a.aus.resolve(), 60.0 if a.lokal else a.zeit)
    print(urteil_zeile(erg), flush=True)


if __name__ == "__main__":
    main()
