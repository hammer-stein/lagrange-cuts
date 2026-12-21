"""Einen Auftrag mit dem Originalcode von Chen & Luedtke auf SNIP ausführen.

Aufruf (durch lauf.py): python auftrag.py <jobordner>
Der Jobordner enthält auftrag.json, Instances/SNIP (Verweis oder Kopie), Results/ und gurobi.env.
Der C&L-Code liest relativ zum Arbeitsordner und wird nicht verändert. Er liegt vollständig unter
BDD3/SSLP/daten/chen_luedtke (runTest.py importiert auch sslpMaster und sslpvMaster; master.py, snipMaster.py und
runTest.py sind bitgleich mit der Kopie unter BDD3/SNIP/daten/chen_luedtke).
"""
import json
import os
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parents[2] / "SSLP" / "daten" / "chen_luedtke"


def spitze_mb() -> float | None:
    """Höchster Arbeitsspeicher dieses Prozesses in MB (macOS, Linux, Windows)."""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
            pmc = PMC()
            pmc.cb = ctypes.sizeof(PMC)
            k32 = ctypes.WinDLL("kernel32")
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            ctypes.WinDLL("psapi").GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
            return pmc.PeakWorkingSetSize / 2**20
        import resource
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return r / 2**20 if sys.platform == "darwin" else r / 2**10   # macOS: Byte, Linux: KB
    except Exception:                               # Messung darf den Lauf nie stören
        return None


def reparatur_benderscuts(snipMaster) -> None:
    """[C1] Fehler im veröffentlichten C&L-Code (Commit f68d740): `SNIPinst.SolveBendersSub` hängt jede
    Benders-Steigung an `self.BendersCuts[s]` an, das nirgends angelegt wird (AttributeError schon in
    `BuildPrimal`). Das Feld wird in keiner Datei gelesen; ein leerer Speicher je Szenario nach `readData` ist
    daher verhaltensneutral. Die C&L-Datei bleibt unverändert, die Reparatur steht nur hier."""
    import numpy as np
    original = snipMaster.SNIPinst.readData

    def readData(self):
        original(self)
        self.BendersCuts = {s: np.empty((0, self.Nfv + 1)) for s in range(self.Nscen)}

    snipMaster.SNIPinst.readData = readData


def reparatur_groessenstatistik(master) -> None:
    """Initialisiert die Logstatistik jeder Runde, auch bei leerem ScenSet."""
    import inspect
    import textwrap

    klasse = master.StochIPinst
    methode = klasse.IterRstrLag
    quelle = textwrap.dedent(inspect.getsource(methode))
    anker = "if len(ScenSet) > 0:"
    if quelle.count(anker) != 1:
        raise RuntimeError("C&L IterRstrLag: Anker der Statistikreparatur fehlt")
    zeile = next(z for z in quelle.splitlines() if z.strip() == anker)
    einzug = zeile[:-len(anker)]
    quelle = quelle.replace(zeile, einzug + "MaxSize = MinSize = None\n" + zeile)
    namespace = {}
    exec(compile(quelle, inspect.getfile(methode), "exec"), methode.__globals__, namespace)
    klasse.IterRstrLag = namespace["IterRstrLag"]


def main() -> None:
    job = Path(sys.argv[1]).resolve()
    os.chdir(job)                                   # C&L: 'Instances/SNIP/…', 'Results/…'
    a = json.loads((job / "auftrag.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(CODE))
    import gurobipy                                 # noqa: E402
    import numpy                                    # noqa: E402
    import runTest                                  # noqa: E402
    import snipMaster                               # noqa: E402
    reparatur_groessenstatistik(runTest.master)
    reparatur_benderscuts(snipMaster)               # dasselbe Modul, das runTest.RunSnip benutzt

    t0 = time.time()
    status = {"start": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "gurobi": ".".join(map(str, gurobipy.gurobi.version())), "numpy": numpy.__version__}
    try:
        runTest.RunSnip(a["instanz"], a["budget"], a["snipno"], **a["kwargs"])
        status["ok"] = True
    except Exception as exc:                        # Fehler festhalten, nicht verschlucken
        status["ok"] = False
        status["fehler"] = repr(exc)
        raise
    finally:
        status["wandzeit_s"] = time.time() - t0
        status["ende"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        status["speicher_spitze_mb"] = spitze_mb()
        (job / "status.json").write_text(json.dumps(status, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
