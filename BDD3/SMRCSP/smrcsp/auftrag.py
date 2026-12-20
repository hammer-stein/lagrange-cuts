"""Einen Auftrag ausführen: python -m smrcsp.auftrag <jobordner>

Der Jobordner enthält auftrag.json (instanz, verfahren, zeit), Results/ und gurobi.env (Threads 1).
Verfahren:
  lbc  RLS = RstrMIP (δ 0,5, K 10, Frühabbruch) mit dem Originalcode von C&L, dann Branch-and-Cut (wie Tab. 2 bei C&L)
  lbc-K<k>-d<δ>  RLS mit anderem K bzw. δ (Kandidaten der Eichung S2, PAKET_PLAN.md), sonst wie lbc
  bbc  Benders (Level-Methode) + Integer-L-Shaped im Branch-and-Cut (Originalcode C&L, wie BBC)
  ef   erweiterte Form mit Gurobi
  dx-<ARM>-<lesart>  Nachbau Deng & Xie (smrcsp/dx.py), ARM ∈ L, B, SB, R, lesart ∈ dx.LESARTEN (z. B. dx-R-muster)
Ergebnis: ergebnis.json (ObjVal, ObjBnd, TotalTime, Nodes, …) und status.json (mit Spitzenspeicher und SHA-256 der
Instanzdatei).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

LBC = dict(method=4, ifBnC=True, earlyTmn=True, gapTolCoef=0.5, maxNum=10, newn=True, mip=True)
BBC = dict(method=1, ifBnC=True)


def _letzte_zeile(datei: Path) -> dict:
    zeilen = [z for z in datei.read_text().splitlines() if z.startswith("ObjVal:")]
    if not zeilen:
        return {}
    erg = {}
    for teil in zeilen[-1].split("\t"):
        k, _, v = teil.partition(":")
        try:
            erg[k.strip()] = float(v)
        except ValueError:
            erg[k.strip()] = v.strip()
    return erg


def lbc_parameter(verfahren: str) -> dict:
    """lbc bzw. lbc-K<k>-d<δ> → Parameter für cl_klasse.lauf (nur K = maxNum und δ = gapTolCoef ändern sich)."""
    kw = dict(LBC)
    for teil in verfahren.split("-")[1:]:
        if teil.startswith("K"):
            kw["maxNum"] = int(teil[1:])
        elif teil.startswith("d"):
            kw["gapTolCoef"] = float(teil[1:])
        else:
            raise ValueError(f"unbekannter Parameter {teil!r} in {verfahren!r}")
    return kw


def spitzenspeicher_mb() -> float | None:
    """Spitzenspeicher dieses Prozesses (einschließlich Gurobi) in MB: Windows PeakWorkingSetSize, sonst ru_maxrss."""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                            ("PeakPagefileUsage", ctypes.c_size_t)]
            pmc = PMC()
            pmc.cb = ctypes.sizeof(PMC)
            prozess = ctypes.windll.kernel32.GetCurrentProcess
            prozess.restype = wintypes.HANDLE
            messen = ctypes.windll.psapi.GetProcessMemoryInfo
            messen.argtypes = (wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD)
            messen.restype = wintypes.BOOL
            if not messen(prozess(), ctypes.byref(pmc), pmc.cb):
                return None
            return pmc.PeakWorkingSetSize / 2**20
        import resource
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return r / 2**20 if sys.platform == "darwin" else r / 2**10
    except Exception:          # nur Messung, nie den Auftrag gefährden
        return None


def main() -> None:
    job = Path(sys.argv[1]).resolve()
    os.chdir(job)
    a = json.loads((job / "auftrag.json").read_text())
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import gurobipy  # noqa: E402
    from smrcsp.daten import Instanz  # noqa: E402

    t0 = time.time()
    status = {"start": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
              "sha256_instanz": hashlib.sha256(Path(a["instanz"]).read_bytes()).hexdigest()}
    try:
        inst = Instanz.laden(Path(a["instanz"]))
        if a["verfahren"].startswith("dx-"):
            from smrcsp.dx import DX, LESARTEN
            _, arm, lesart = a["verfahren"].split("-", 2)
            erg = DX(inst, LESARTEN[lesart], threads=int(a.get("threads", 1))).loese(
                arm, zeit=a["zeit"], log=str(job / "Results" / f"{inst.name}_{a['verfahren']}.log"))
        elif a["verfahren"] == "ef":
            from smrcsp.ef import loese_ef
            erg = loese_ef(inst, a["zeit"], log=str(job / "Results" / f"{inst.name}_EF.log"))
        else:
            from smrcsp import cl_klasse
            kw = lbc_parameter(a["verfahren"]) if a["verfahren"].startswith("lbc") else dict(BBC)
            cl_klasse.lauf(a["instanz"], tTotalLimit=a["zeit"], **kw)
            datei = job / "Results" / f"{inst.name}_{'BnC' if a['verfahren'].startswith('lbc') else 'BendersBnC'}.txt"
            erg = {"verfahren": a["verfahren"], **_letzte_zeile(datei)}
        if not {"ObjVal", "ObjBnd", "TotalTime"} <= erg.keys():
            raise ValueError(f"Unvollständiges Solver-Ergebnis: {a['verfahren']}")
        erg["sha256_instanz"] = status["sha256_instanz"]
        erg["instanz"] = inst.name
        (job / "ergebnis.json").write_text(json.dumps(erg, indent=1))
        status["ok"] = True
    except Exception as exc:
        status["ok"] = False
        status["fehler"] = repr(exc)
        raise
    finally:
        status["wandzeit_s"] = time.time() - t0
        status["speicher_mb"] = spitzenspeicher_mb()
        (job / "status.json").write_text(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
