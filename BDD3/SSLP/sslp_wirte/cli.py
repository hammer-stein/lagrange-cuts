"""Aufrufe der SSLP-Wirte (aus BDD3/SSLP).

  ../PROX/.venv-bdd3/bin/python -m sslp_wirte.cli cl --instanzen sslp1_50_40_50 --zeit 120 --label test
  ../PROX/.venv-bdd3/bin/python -m sslp_wirte.cli cl --instanzen alle --parallel 4 --label cl_basis

Je Lauf ein Ordner ergebnisse/<zeit>_<label>/<instanz>__<verfahren>/ mit ergebnis.json, ergebnis.txt (C&L-Format)
und stdout.log; die Suite bekommt meta.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .daten import INSTANZEN, SSLP


def _cl_konfig(a) -> dict:
    return dict(K=a.K, delta=a.delta, zeitlimit=a.zeit, mip=a.art == "rstrmip", newn=a.art != "rstr1",
                early=a.early, f32=a.f32, threads=a.threads, basis_zeit=a.basis_zeit)


def einzellauf(argv: list[str]) -> None:
    """Ein Lauf im eigenen Prozess: argv = [ordner]; Auftrag aus ordner/auftrag.json."""
    ordner = Path(argv[0])
    a = json.loads((ordner / "auftrag.json").read_text())
    from .cl import KonfigCL, rstr_lag
    from .daten import laden
    erg = rstr_lag(laden(a["instanz"]), KonfigCL(**a["konfig"]), ausgabe=ordner / "ergebnis")
    print(f"fertig: LB {erg['lb']}, Runden {erg['runden']}, Abbruch {erg['abbruch']}", flush=True)


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "_einzel":
        return einzellauf(sys.argv[2:])
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("wirt", choices=["cl"])
    p.add_argument("--instanzen", default="alle")
    p.add_argument("--art", choices=["rstrmip", "rstr1", "rstr2"], default="rstrmip")
    p.add_argument("--K", type=int, default=10)
    p.add_argument("--delta", type=float, default=0.5)
    p.add_argument("--zeit", type=float, default=3600.0)
    p.add_argument("--early", action="store_true")
    p.add_argument("--f32", action="store_true", help="Rechnung wie Original unter NumPy 2 (nur Prüfung, [K3])")
    p.add_argument("--threads", type=int, default=1)
    p.add_argument("--basis-zeit", type=float, default=None, help="Zeitlimit je Auswahl-MIP in s ([K5])")
    p.add_argument("--parallel", type=int, default=1)
    p.add_argument("--label", default="lauf")
    a = p.parse_args()

    instanzen = INSTANZEN if a.instanzen == "alle" else a.instanzen.split(",")
    konfig = _cl_konfig(a)
    from .cl import KonfigCL
    verf = KonfigCL(**konfig).name() + ("_f32" if a.f32 else "")
    jetzt = dt.datetime.now().astimezone()
    suite = SSLP / "ergebnisse" / f"{jetzt:%Y%m%d-%H%M%S}_{a.label}"
    jobs = []
    for inst in instanzen:
        job = suite / f"{inst}__{verf}"
        job.mkdir(parents=True)
        (job / "auftrag.json").write_text(json.dumps({"wirt": a.wirt, "instanz": inst, "konfig": konfig}, indent=1))
        jobs.append(job)
    import gurobipy
    import numpy
    meta = {"start": jetzt.isoformat(timespec="seconds"), "befehl": " ".join(sys.argv), "wirt": a.wirt,
            "verfahren": verf, "konfig": konfig, "instanzen": instanzen, "parallel": a.parallel,
            "python": platform.python_version(), "numpy": numpy.__version__,
            "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
            "rechner": {"system": platform.platform(), "cpu": platform.machine(), "kerne": os.cpu_count()}}
    (suite / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    print(f"Suite {suite.relative_to(SSLP)}: {len(jobs)} Läufe, {a.parallel} parallel", flush=True)

    def ausfuehren(job: Path) -> int:
        with open(job / "stdout.log", "w") as log:
            r = subprocess.run([sys.executable, "-m", "sslp_wirte.cli", "_einzel", str(job)], cwd=SSLP,
                               stdout=log, stderr=subprocess.STDOUT)
        print(f"[{dt.datetime.now():%H:%M:%S}] {job.name}: Rückgabe {r.returncode}", flush=True)
        return r.returncode

    with ThreadPoolExecutor(max_workers=a.parallel) as ex:
        codes = list(ex.map(ausfuehren, jobs))
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    meta["rueckgaben"] = {j.name: c for j, c in zip(jobs, codes)}
    (suite / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
