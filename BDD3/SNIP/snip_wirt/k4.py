"""Prüfregel [K4] für SNIP (S2): der Nachbau folgt dem C&L-Original bitgleich.

Verglichen wird je Verfahren auf derselben Instanz, demselben Rechner und mit Gurobi 10:
- bbc (Benders cutpl + B&C): LB und Cuts gesamt je Benders-Iteration (`*_BendersBnC.txt`), dann der B&C-Wert;
- rstrmip20 / lbc (RstrMIP K 20 bzw. K 10 mit earlyTmn): LB, Cuts gesamt und Unterprobleme je Runde
  (`*_IterRstrLag_*.txt`); bei lbc zusätzlich der B&C-Wert (`*_BnC.txt`).
Bitgleich heißt: LB als float gleich (C&L schreibt `str(float)`, also verlustfrei), Zähler gleich. Verglichen wird
bis zur letzten Runde, die beide innerhalb ihres Limits abgeschlossen haben (das Zeitlimit trennt die Läufe, der
Nachbau ist schneller). Der B&C-Wert muss bis 1e-6 relativ gleich sein (der Baum selbst ist nicht Teil von [K4]:
Gurobi-Callbacks laufen in anderer Reihenfolge).

Urteil (vorab festgelegt): bestanden, wenn je Vergleich mindestens eine gemeinsame Runde bzw. Iteration besteht und
alle gemeinsamen bitgleich sind, und die B&C-Werte passen. Eine Zeile `URTEIL k4 bestanden=… …` am Ende.

Aufrufe (aus BDD3/SNIP, Python aus .venv-g10):
  python -m snip_wirt.k4 nachbau --instanz instance0_50 --verfahren lbc --aus <ordner>
  python -m snip_wirt.k4 vergleich --original <C&L-Jobordner> --nachbau <ordner>
  python -m snip_wirt.k4 suite --original <S1-Suite r1> --aus <ordner> [--parallel 12]   # alle Paare, dann Urteil
  python -m snip_wirt.k4 lokal                                                        # Kleinstinstanz, Sekunden
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from snip_wirt import wirt

SNIP = wirt.SNIP
TAKT = {"bbc": dict(K=None, zeit=7200.0), "rstrmip20": dict(K=20, zeit=3600.0, early=False, bnc=False),
        "lbc": dict(K=10, zeit=7200.0, early=True, bnc=True)}


# ---------------------------------------------------------------------------------------------------- Nachbau
def nachbau(inst: wirt.InstanzSNIP, verfahren: str, aus: Path, zeit: float | None = None) -> dict:
    aus.mkdir(parents=True, exist_ok=True)
    t = TAKT[verfahren]
    zeit = zeit if zeit is not None else t["zeit"]
    if verfahren == "bbc":                       # RunSnip method 1: addBenders(cutpl, store) + BendersBnC
        z = wirt.zustand(inst)
        t0 = time.time()
        z.benders_level(tol=1e-4, zeitlimit=3600.0)
        t_cut = time.time() - t0
        b = wirt.branch_and_cut(z, zeit - t_cut, log=str(aus / "bnc.log"))
        erg = dict(verfahren=verfahren, instanz=inst.name, benders=z.benders_protokoll,
                   lp_schranke=z.benders_protokoll[-1][0], wurzel_zeit=t_cut, bnc=b)
    else:
        r = wirt.rls(inst, zeit=zeit, K=t["K"], early=t["early"], bnc=t["bnc"], ordner=aus)
        erg = dict(verfahren=verfahren, instanz=inst.name, runden=[(v["lb"], v["n_cuts"], v["n_unter"], v["zeit"])
                                                                   for v in r["verlauf"]],
                   lp_schranke=r["lp_schranke"], wurzel_zeit=r["wurzel_zeit"], abbruch=r["abbruch"], bnc=r["bnc"])
    (aus / "k4_nachbau.json").write_text(json.dumps(erg, indent=1, default=float), encoding="utf-8")
    return erg


# ---------------------------------------------------------------------------------------------------- Original lesen
def _zeilen(datei: Path) -> list[list[str]]:
    return [z.rstrip("\n").split("\t") for z in datei.read_text().splitlines() if z.strip()]


def original_lesen(job: Path) -> dict:
    """Aus einem C&L-Jobordner (repro_cl): Benders-Iterationen, RstrMIP-Runden, B&C-Wert."""
    res = job / "Results"
    erg: dict = {}
    for d in res.glob("*_BendersBnC.txt"):
        it, werte = [], []
        for z in _zeilen(d):
            if z[0].startswith("method="):
                continue
            if z[0].startswith("ObjVal") or z[0].startswith("*ObjVal"):
                werte.append(float(z[0].split(":")[1]))
                continue
            it.append((float(z[2]), int(z[15])))         # LB, Ncuts
        erg["benders"], erg["bnc_wert"] = it, werte[0] if werte else None
    for d in res.glob("*_IterRstrLag_*.txt"):
        erg["runden"] = [(float(z[2]), int(z[15]), int(z[16]), float(z[1])) for z in _zeilen(d)
                         if not z[0].startswith("BendersMethod")]
    for d in res.glob("*_BnC.txt"):
        zeilen = _zeilen(d)
        w = [float(z[0].split(":")[1]) for z in zeilen if z[0].startswith("ObjVal")]
        erg["bnc_wert"] = w[0] if w else None
        erg["runden"] = [(float(z[2]), int(z[15]), int(z[16]), float(z[1]))
                         for z in zeilen if z[0].isdigit()]
    return erg


# ---------------------------------------------------------------------------------------------------- Vergleich
def vergleichen(orig: dict, nach: dict) -> dict:
    out: dict = dict(ok=True, gemeinsam=0, erste_abweichung=None)
    if nach["verfahren"] == "bbc":
        a, b = orig.get("benders", []), [tuple(v) for v in nach["benders"]]
        felder = ("LB", "Cuts")
    else:
        a = [r[:3] for r in orig.get("runden", [])]
        b = [tuple(r[:3]) for r in nach["runden"]]
        felder = ("LB", "Cuts", "Unterprobleme")
        # die letzte Runde eines Laufs, den das Zeitlimit beendet hat, ist nicht vergleichbar (Limit mitten in der Runde)
        if nach.get("abbruch") == "zeit" and b:
            b = b[:-1]
        if len(orig.get("runden", [])) and orig["runden"][-1][3] >= TAKT[nach["verfahren"]]["zeit"] - 1:
            a = a[:-1]
    n = min(len(a), len(b))
    out["gemeinsam"], out["n_original"], out["n_nachbau"] = n, len(a), len(b)
    for i in range(n):
        if tuple(a[i]) != tuple(b[i]):
            out["ok"] = False
            out["erste_abweichung"] = dict(index=i + 1, original=dict(zip(felder, a[i])), nachbau=dict(zip(felder, b[i])))
            break
    if n == 0:
        out["ok"] = False
    w_o, w_n = orig.get("bnc_wert"), (nach.get("bnc") or {}).get("wert")
    if w_o is not None or w_n is not None:
        out["bnc"] = dict(original=w_o, nachbau=w_n)
        if w_o is None or w_n is None or abs(w_o - w_n) > 1e-6 * max(abs(w_o), 1e-10):
            out["ok"] = False
    return out


def urteil_zeile(ergebnisse: dict) -> str:
    ok = all(e["ok"] for e in ergebnisse.values()) and len(ergebnisse) > 0
    teile = " ".join(f"{k}={'ja' if e['ok'] else 'nein'}({e['gemeinsam']})" for k, e in sorted(ergebnisse.items()))
    return f"URTEIL k4 bestanden={'ja' if ok else 'nein'} {teile}"


# ---------------------------------------------------------------------------------------------------- Original rechnen
def original_rechnen(ordner_instanz: Path, basis: str, budget: int, verfahren: str, job: Path,
                     zeit: float | None = None) -> Path:
    """C&L-Original (repro_cl/auftrag.py) auf einer Instanz eines beliebigen Ordners im C&L-Format."""
    sys.path.insert(0, str(SNIP / "repro_cl"))
    from verfahren import aufruf
    kw, _ = aufruf(verfahren, zeit, None, None)
    if job.exists():
        shutil.rmtree(job)
    (job / "Results").mkdir(parents=True)
    (job / "Instances" / "SNIP").mkdir(parents=True)
    for f in ordner_instanz.iterdir():
        if f.is_file():
            shutil.copy(f, job / "Instances" / "SNIP" / f.name)
    (job / "gurobi.env").write_text("Threads 1\n", encoding="utf-8")
    (job / "auftrag.json").write_text(json.dumps({"instanz": basis, "budget": budget, "snipno": 3,
                                                  "verfahren": verfahren, "kwargs": kw}), encoding="utf-8")
    env = dict(os.environ, PYTHONUTF8="1")
    with open(job / "stdout.log", "w", encoding="utf-8") as f:
        subprocess.run([sys.executable, str(SNIP / "repro_cl" / "auftrag.py"), str(job)], cwd=job, env=env,
                       stdout=f, stderr=subprocess.STDOUT, check=True)
    return job


def lokal(aus: Path, saat: int = 7, budget: int = 3) -> dict:
    """Kleinstinstanz: Original und Nachbau für bbc und lbc; Rückgabe je Verfahren das Vergleichsergebnis."""
    from snip_wirt.generator import klein
    daten = aus / "instanz"
    basis = klein(daten, saat)
    inst = wirt.laden(f"{basis}_{budget}", ordner=daten)
    erg = {}
    for v in ("bbc", "lbc"):
        job = original_rechnen(daten, basis, budget, v, aus / f"original_{v}", zeit=600)
        n = nachbau(inst, v, aus / f"nachbau_{v}", zeit=600)
        erg[v] = vergleichen(original_lesen(job), json.loads(json.dumps(n, default=float)))
    return erg


def suite(original: Path, aus: Path, parallel: int) -> dict:
    """Alle C&L-Aufträge einer S1-Suite (Ordner `<instanz>__<verfahren>`) mit dem Nachbau nachrechnen und vergleichen."""
    paare = [j for j in sorted(original.iterdir()) if j.is_dir() and "__" in j.name
             and j.name.split("__")[1] in TAKT and (j / "status.json").exists()]

    def eins(job: Path):
        inst_name, v = job.name.split("__")
        ziel = aus / job.name
        if (ziel / "k4_nachbau.json").exists():
            n = json.loads((ziel / "k4_nachbau.json").read_text(encoding="utf-8"))
        else:
            n = nachbau(wirt.laden(inst_name), v, ziel)
            n = json.loads(json.dumps(n, default=float))
        return job.name, vergleichen(original_lesen(job), n)

    aus.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(parallel) as ex:
        ergebnisse = dict(ex.map(eins, paare))
    (aus / "k4.json").write_text(json.dumps(ergebnisse, indent=1, default=float), encoding="utf-8")
    zeile = urteil_zeile(ergebnisse)
    (aus / "k4.md").write_text("# [K4] SNIP: Nachbau gegen Original\n\n" + "\n".join(
        f"- {k}: {'bitgleich' if e['ok'] else 'ABWEICHUNG'} in {e['gemeinsam']} gemeinsamen Schritten"
        f" (Original {e['n_original']}, Nachbau {e['n_nachbau']})"
        + (f"; erste Abweichung {e['erste_abweichung']}" if e["erste_abweichung"] else "")
        + (f"; B&C {e['bnc']}" if "bnc" in e else "") for k, e in sorted(ergebnisse.items())) + f"\n\n{zeile}\n",
        encoding="utf-8")
    print(zeile, flush=True)
    return ergebnisse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["nachbau", "vergleich", "suite", "lokal"])
    ap.add_argument("--instanz")
    ap.add_argument("--verfahren", choices=list(TAKT))
    ap.add_argument("--aus", type=Path)
    ap.add_argument("--original", type=Path)
    ap.add_argument("--nachbau", type=Path)
    ap.add_argument("--zeit", type=float, default=None)
    ap.add_argument("--parallel", type=int, default=12)
    a = ap.parse_args()
    if a.modus == "nachbau":
        nachbau(wirt.laden(a.instanz), a.verfahren, a.aus, a.zeit)
    elif a.modus == "vergleich":
        n = json.loads((a.nachbau / "k4_nachbau.json").read_text(encoding="utf-8"))
        e = vergleichen(original_lesen(a.original), n)
        print(json.dumps(e, indent=1))
        print(urteil_zeile({a.original.name: e}))
    elif a.modus == "suite":
        suite(a.original, a.aus, a.parallel)
    else:
        aus = a.aus or Path(os.environ.get("TMPDIR", "/tmp")) / "snip_k4_lokal"
        e = lokal(aus)
        print(json.dumps(e, indent=1, default=float))
        print(urteil_zeile(e))


if __name__ == "__main__":
    main()
