"""Suite anlegen und ausführen.

  python -m smrcsp.lauf --klassen 7,5,10,10 7,5,10,100 --saaten 1 2 --verfahren lbc bbc ef --zeit 3600 \
                        --parallel 4 --label v2v3
  python -m smrcsp.lauf --auswerten ergebnisse/<suite>

Klasse = |J|,|J_B|,T,N. Instanzen werden in der Suite erzeugt (instanzen/*.json). Aufträge verschränkt
(Instanz × Verfahren reihum), jeder in eigenem Ordner mit gurobi.env (Threads 1), Python aus BDD3/SSLP/.venv-g10.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
# Python der Aufträge = Python des Steuerprozesses (BDD3/SSLP/.venv-g10, auf dem Mac bin/python, unter Windows
# Scripts\\python.exe)
PYTHON = Path(sys.executable)


def anlegen(args) -> Path:
    from smrcsp.daten import erzeugen

    suite = WURZEL / "ergebnisse" / f"{time.strftime('%Y%m%d-%H%M%S')}_{args.label}"
    (suite / "instanzen").mkdir(parents=True)
    jobs = []
    for kl in args.klassen:
        nJ, nB, T, N = map(int, kl.split(","))
        for saat in args.saaten:
            inst = erzeugen(nJ, nB, T, N, saat=saat, K=args.K)
            pfad = suite / "instanzen" / f"{inst.name}.json"
            inst.speichern(pfad)
            for v in args.verfahren:
                jobs.append((inst.name, v, pfad))
    for name, v, pfad in jobs:
        job = suite / "jobs" / f"{name}__{v}"
        (job / "Results").mkdir(parents=True)
        (job / "gurobi.env").write_text(f"Threads {args.threads}\n")
        (job / "auftrag.json").write_text(json.dumps({"instanz": str(pfad), "verfahren": v, "zeit": args.zeit}))
    (suite / "meta.json").write_text(json.dumps({**vars(args), "python": str(PYTHON), "jobs": len(jobs)}, indent=1))
    return suite


def fertig(job: Path) -> bool:
    st = job / "status.json"
    return st.exists() and json.loads(st.read_text()).get("ok") is True and (job / "ergebnis.json").exists()


def ausfuehren(suite: Path, parallel: int, fortsetzen: bool = False, nur: str | None = None,
               frist: float | None = None) -> None:
    """Alle Aufträge der Suite; fortsetzen: fertige (status ok und ergebnis.json) überspringen.
    nur: nur Aufträge, deren Name diese Zeichenkette enthält (z. B. eine Klasse "smrcsp_5_5_10_10_").
    frist: Zeitpunkt (time.time()), nach dem kein Auftrag mehr startet (Budget einer Paketstufe).
    Sauber pausieren: nur diesen Steuerprozess beenden, laufende Aufträge laufen als eigene Prozesse zu Ende."""
    jobs = sorted((suite / "jobs").iterdir())
    if nur:
        jobs = [j for j in jobs if nur in j.name]
        print(f"nur {nur}: {len(jobs)} Aufträge", flush=True)
    if fortsetzen:
        alle = len(jobs)
        jobs = [j for j in jobs if not fertig(j)]
        print(f"fortsetzen: {alle - len(jobs)} fertig, {len(jobs)} offen", flush=True)
    # verschränkt: zuerst alle Verfahren der ersten Instanz, dann der zweiten, ...
    def eins(job: Path) -> None:
        if frist is not None and time.time() > frist:        # Budget der Stufe erschöpft: nicht mehr starten
            return
        with open(job / "stdout.log", "w") as out:
            prozess = subprocess.run([str(PYTHON), "-m", "smrcsp.auftrag", str(job)], cwd=WURZEL, stdout=out,
                           stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUTF8": "1"})
        if prozess.returncode and not fertig(job):
            st = job / "status.json"
            if not st.exists() or json.loads(st.read_text()).get("ok") is not False:
                st.write_text(json.dumps({"ok": False, "fehler": f"Exitcode {prozess.returncode}"}))
        print(f"{'fertig' if fertig(job) else 'Fehler'}: {job.name}", flush=True)
    with ThreadPoolExecutor(max_workers=parallel) as ex:
        list(ex.map(eins, jobs))


def auswerten(suite: Path) -> str:
    zeilen = {}
    for job in sorted((suite / "jobs").iterdir()):
        name, v = job.name.split("__")
        e = job / "ergebnis.json"
        zeilen.setdefault(name, {})[v] = json.loads(e.read_text()) if e.exists() else None
    verfahren = sorted({v for d in zeilen.values() for v in d})
    kopf = "| Instanz | " + " | ".join(f"{v}: Zeit / Lücke / Knoten" for v in verfahren) + " |"
    out = [kopf, "|" + "---|" * (len(verfahren) + 1)]
    for name, d in zeilen.items():
        zellen = []
        for v in verfahren:
            e = d.get(v)
            if not e or "ObjVal" not in e:
                zellen.append("–")
                continue
            ub, lb = float(e["ObjVal"]), float(e["ObjBnd"])
            luecke = 100 * (ub - lb) / abs(lb) if lb else float("nan")   # wie Deng & Xie: / |LB|
            zellen.append(f"{e['TotalTime']:.1f} s / {luecke:.2f} % / {int(float(e.get('Nodes', 0)))}")
        out.append(f"| {name} | " + " | ".join(zellen) + " |")
    text = "\n".join(out)
    (suite / "ERGEBNIS.md").write_text(text + "\n")
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--klassen", nargs="+")
    ap.add_argument("--saaten", nargs="+", type=int, default=[1])
    ap.add_argument("--verfahren", nargs="+", default=["lbc", "bbc", "ef"])
    ap.add_argument("--zeit", type=float, default=3600)
    ap.add_argument("--K", type=int, default=3)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--label", default="lauf")
    ap.add_argument("--auswerten")
    ap.add_argument("--fortsetzen", help="vorhandene Suite fortsetzen (fertige Aufträge überspringen)")
    args = ap.parse_args()
    if args.auswerten:
        print(auswerten(Path(args.auswerten)))
        return
    if args.fortsetzen:
        suite = Path(args.fortsetzen)
        ausfuehren(suite, args.parallel, fortsetzen=True)
        print(auswerten(suite))
        return
    suite = anlegen(args)
    print(f"Suite: {suite}", flush=True)
    ausfuehren(suite, args.parallel)
    print(auswerten(suite))


if __name__ == "__main__":
    sys.path.insert(0, str(WURZEL))
    main()
