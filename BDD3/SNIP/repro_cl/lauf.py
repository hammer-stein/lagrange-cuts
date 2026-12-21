"""Reproduktionsläufe von Chen & Luedtke (2022) auf SNIP mit ihrem Originalcode (Gurobi 10, .venv-g10).

Beispiele (aus BDD3/SNIP; auf der WS08 ..\\SSLP\\.venv-g10\\Scripts\\python.exe):
  ../SSLP/.venv-g10/bin/python repro_cl/lauf.py --liste
  ../SSLP/.venv-g10/bin/python repro_cl/lauf.py --stufe r0 --parallel 3
  ../SSLP/.venv-g10/bin/python repro_cl/lauf.py --stufe r1 --parallel 12
  ../SSLP/.venv-g10/bin/python repro_cl/lauf.py --stufe r2 --parallel 60
  ../SSLP/.venv-g10/bin/python repro_cl/lauf.py --stufe tab5 --parallel 20
  ../SSLP/.venv-g10/bin/python repro_cl/lauf.py --fortsetzen ergebnisse/<suite> --parallel 12

Je Auftrag ein Ordner <suite>/<instanz>__<verfahren>/ mit eigenem Results/ (der C&L-Code hängt an Dateien an),
Instances/SNIP (Verweis auf daten/chen_luedtke/Instances_SNIP, unter Windows ohne Verweisrecht eine Kopie),
gurobi.env (Threads), stdout.log und status.json. Die Suite bekommt meta.json mit Versionen, Rechner und Konfiguration.
Reihenfolge: Verfahren der Reihe nach (bbc, rstrmip20, lbc), innerhalb davon die Instanzen.
"""
import argparse
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from verfahren import GRUPPEN, INSTANZEN, SNIPNO, VERFAHREN, aufruf

SNIP = Path(__file__).resolve().parents[1]
DATEN = SNIP / "daten" / "chen_luedtke"
COMMIT = "f68d740fc32e96cdd67b736ecb23328593076449"

# Vorab festgelegte Stufen (today/plan-snip-replikation.md, Abschnitt 3)
STUFEN = {
    "r0": [("bbc", "instance0_30", None), ("bbc", "instance0_50", None), ("rstrmip20", "instance0_50", 900)],
    "r1": [(v, f"instance0_{b}", None) for v in GRUPPEN["kern"] for b in (30, 50, 70, 90)],
    "r2": [(v, i, None) for v in GRUPPEN["kern"] for i in INSTANZEN],
    "tab5": [("bbc5", i, None) for i in INSTANZEN],
}


def instanzen_verknuepfen(job: Path) -> None:
    ziel = job / "Instances" / "SNIP"
    try:
        os.symlink(DATEN / "Instances_SNIP", ziel, target_is_directory=True)
    except OSError:                                 # Windows ohne Entwicklermodus: Kopie (4 MB)
        shutil.copytree(DATEN / "Instances_SNIP", ziel)


def job_anlegen(suite: Path, inst: str, v: str, zeit: float | None, args) -> Path:
    kw, dateien = aufruf(v, zeit, args.delta, args.K)
    name, budget = inst.rsplit("_", 1)
    job = suite / f"{inst}__{v}"
    (job / "Results").mkdir(parents=True)
    (job / "Instances").mkdir()
    instanzen_verknuepfen(job)
    (job / "gurobi.env").write_text(f"Threads {args.threads}\n", encoding="utf-8")
    (job / "auftrag.json").write_text(json.dumps(
        {"instanz": name, "budget": int(budget), "snipno": SNIPNO, "verfahren": v, "kwargs": kw,
         "ergebnisdateien": [f"{inst}_{SNIPNO}_{d}" for d in dateien]}, indent=1), encoding="utf-8")
    return job


def fertig(job: Path) -> bool:
    s = job / "status.json"
    return s.exists() and json.loads(s.read_text(encoding="utf-8")).get("ok") is True


def beiseite(job: Path) -> None:
    """Abgebrochenen Auftrag neu aufsetzen: C&L hängt an Dateien an, also Results/ und Protokolle umbenennen."""
    n = 1
    while (job / f"abgebrochen_{n}").exists():
        n += 1
    alt = job / f"abgebrochen_{n}"
    alt.mkdir()
    for teil in ("Results", "stdout.log", "status.json"):
        if (job / teil).exists():
            shutil.move(str(job / teil), str(alt / teil))
    (job / "Results").mkdir()


def job_ausfuehren(job: Path) -> int:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1")
    with open(job / "stdout.log", "w", encoding="utf-8") as log:
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("auftrag.py")), str(job)],
                           cwd=job, stdout=log, stderr=subprocess.STDOUT, env=env)
    print(f"[{dt.datetime.now():%H:%M:%S}] {job.name}: Rückgabe {r.returncode}", flush=True)
    return r.returncode


def ausfuehren(suite: Path, jobs: list[Path], meta: dict, parallel: int) -> None:
    print(f"Suite {suite.relative_to(SNIP)}: {len(jobs)} Aufträge, {parallel} parallel", flush=True)
    with ThreadPoolExecutor(max_workers=parallel) as ex:
        codes = list(ex.map(job_ausfuehren, jobs))
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    meta.setdefault("rueckgaben", {}).update({j.name: c for j, c in zip(jobs, codes)})
    (suite / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"fertig: {sum(c == 0 for c in codes)}/{len(codes)} mit Rückgabe 0; Vergleich:",
          f"repro_cl/vergleich.py {suite.relative_to(SNIP)}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--stufe", choices=sorted(STUFEN), help="vorab festgelegte Auftragsliste")
    p.add_argument("--fortsetzen", help="Suite: nur Aufträge ohne status ok neu rechnen (alte Dateien beiseite)")
    p.add_argument("--verfahren", help="Kurzname, Komma-Liste oder Gruppe (kern = bbc,rstrmip20,lbc)")
    p.add_argument("--instanzen", default="alle", help="'alle' oder Komma-Liste, z. B. instance0_50")
    p.add_argument("--zeit", type=float, help="Zeitlimit in s (Standard: wie bei C&L)")
    p.add_argument("--delta", type=float, help="δ (gapTolCoef), Standard 0,5")
    p.add_argument("--K", type=int, help="Basisgröße K")
    p.add_argument("--threads", type=int, default=1, help="Gurobi-Threads je Lauf (Standard 1)")
    p.add_argument("--parallel", type=int, default=1, help="gleichzeitige Läufe")
    p.add_argument("--label", help="Name der Suite (Standard: Stufe bzw. 'lauf')")
    p.add_argument("--liste", action="store_true", help="Verfahren, Stufen und Instanzen anzeigen")
    args = p.parse_args()

    if args.fortsetzen:
        suite = Path(args.fortsetzen).resolve()
        meta = json.loads((suite / "meta.json").read_text(encoding="utf-8"))
        offen = [j for j in sorted(p for p in suite.iterdir() if p.is_dir() and "__" in p.name) if not fertig(j)]
        for j in offen:
            beiseite(j)
        meta.setdefault("fortsetzungen", []).append(
            {"zeit": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "auftraege": [j.name for j in offen]})
        ausfuehren(suite, offen, meta, args.parallel)
        return

    if args.liste or not (args.verfahren or args.stufe):
        for k, (beschr, *_rest) in VERFAHREN.items():
            print(f"{k:11s} {beschr}")
        print("Gruppen:", GRUPPEN)
        for s, liste in STUFEN.items():
            kurz = ", ".join(f"{i}/{v}" + (f" ({z:.0f} s)" if z else "") for v, i, z in liste[:12])
            print(f"Stufe {s} ({len(liste)} Aufträge): {kurz}{' …' if len(liste) > 12 else ''}")
        print("Instanzen:", ", ".join(INSTANZEN))
        return

    if args.stufe:
        auftraege = [(v, i, z if args.zeit is None else args.zeit) for v, i, z in STUFEN[args.stufe]]
    else:
        verfahren = []
        for v in args.verfahren.split(","):
            verfahren += GRUPPEN.get(v, [v])
        unbekannt = [v for v in verfahren if v not in VERFAHREN]
        if unbekannt:
            p.error(f"unbekannte Verfahren: {unbekannt}")
        instanzen = INSTANZEN if args.instanzen == "alle" else args.instanzen.split(",")
        auftraege = [(v, i, args.zeit) for v in verfahren for i in instanzen]
    fehlend = sorted({i for _, i, _ in auftraege if i not in INSTANZEN})
    if fehlend:
        p.error(f"unbekannte Instanzen: {fehlend}")

    jetzt = dt.datetime.now().astimezone()
    label = args.label or args.stufe or "lauf"
    suite = SNIP / "ergebnisse" / f"{jetzt:%Y%m%d-%H%M%S}_cl_{label}"
    jobs = [job_anlegen(suite, i, v, z, args) for v, i, z in auftraege]
    import gurobipy
    import numpy
    meta = {
        "start": jetzt.isoformat(timespec="seconds"),
        "befehl": " ".join(sys.argv),
        "stufe": args.stufe,
        "c_l_commit": COMMIT,
        "python": platform.python_version(),
        "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
        "numpy": numpy.__version__,
        "rechner": {"system": platform.platform(), "cpu": platform.processor() or platform.machine(),
                    "kerne": os.cpu_count()},
        "threads_je_lauf": args.threads, "parallel": args.parallel,
        "auftraege": [{"verfahren": v, "instanz": i, "zeit": z} for v, i, z in auftraege],
        "c_l_original": "Python 3.6.5, Gurobi 8.1.1, Intel Core i7-7660U (2 Kerne), 16 GB, Windows; Gurobi-Threads Standard",
    }
    (suite / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    ausfuehren(suite, jobs, meta, args.parallel)


if __name__ == "__main__":
    main()
