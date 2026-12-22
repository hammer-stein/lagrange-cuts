"""Einen Auftrag ausführen: python -m fmcnd.auftrag <jobordner>

auftrag.json:
  {"verfahren": "ef",   "instanz": "r04.5-c0-s16", "zeit": s}
  {"verfahren": "bdd3", "instanz": ..., "seed": 0, "konfig": "K1"|"K2"|"K3", "variante": "BDD3"|"BD",
                        "zeit_wurzel": s, "zeit_gesamt": s}
  {"verfahren": "rls",  "instanz": ..., "seed": 0, "konfig": "R1"|"R2", "zeit": s, "ziel": 0.01}
- ef:   erweiterte Form (Gurobi, 1 Thread, MIPGap 1e-4, mit starken Ungleichungen: gleiches Optimum, schneller).
- bdd3: BDD3-Wirt `fmcnd.algorithmus` (Rahmaniani et al. 2020), Lauf in <job>/lauf/.
- rls:  RLS (Chen & Luedtke 2022) im Nachbau-Kern mit dem FMCND-Wirt `fmcnd.rls_wirt`, dann B&C.
Ergebnis: ergebnis.json, status.json (ok, fehler, wandzeit, gurobi, peak_rss_mib).
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback
from dataclasses import asdict
from pathlib import Path

FMCND = Path(__file__).resolve().parents[1]
if str(FMCND) not in sys.path:
    sys.path.insert(0, str(FMCND))

# BDD3: Paperwerte (§5) und die vorab genannten Lesarten der lokalen Suche (README, Prüfläufe r04.5 19.12.)
KONFIG_BDD3 = {
    "K1": dict(kappa=10, mip_gap=0.005),     # wörtlich: δ0 1e-2, κ 10, γ 0,1 %, Unterprobleme 0,5 %
    "K2": dict(kappa=30, mip_gap=0.005),     # κ 30 (r04.5: 6,64 % → 4,21 %)
    "K3": dict(kappa=30, mip_gap=0.0),       # κ 30, Unterprobleme exakt (r04.5: 3,02 %)
}
# RLS: nur C&L-Einstellungen (LBC auf SSLP; K = 20 wie die C&L-Dateien zu SNIP)
KONFIG_RLS = {
    "R1": dict(K=10, delta=0.5, early=True),
    "R2": dict(K=20, delta=0.5, early=True),
}
SPEICHER_GB = 8.0


def _rss_mib() -> float | None:
    try:
        import resource
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return r / (1024 * 1024) if sys.platform == "darwin" else r / 1024
    except ImportError:                       # Windows
        try:
            import ctypes
            from ctypes import wintypes

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                    (n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                                   "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                                                   "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
            c = PMC()
            c.cb = ctypes.sizeof(PMC)
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi = ctypes.windll.psapi
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            h = k32.GetCurrentProcess()
            if not psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb):
                return None
            return c.PeakWorkingSetSize / (1024 * 1024)
        except Exception:
            return None


def ef(a: dict, job: Path) -> dict:
    from fmcnd.ef import loese_ef
    from fmcnd.rls_wirt import InstanzF
    I = InstanzF.laden(a["instanz"]).roh
    e = loese_ef(I, zeit=float(a["zeit"]), stark=True, threads=1)
    return dict(verfahren="ef", status=e["status"], optimal=e["status"] == 2, wert=e.get("ObjVal"),
                schranke=e.get("ObjBnd"), zeit=e["zeit"], knoten=e.get("Nodes"), y=e.get("y"))


def bdd3(a: dict, job: Path) -> dict:
    from fmcnd.algorithmus import BDD3, Konfig
    from fmcnd.rls_wirt import InstanzF
    I = InstanzF.laden(a["instanz"]).roh
    cfg = Konfig(variante=a.get("variante", "BDD3"), zeit_wurzel=float(a["zeit_wurzel"]),
                 zeit_gesamt=float(a["zeit_gesamt"]), seed=int(a["seed"]), speicher_gb=SPEICHER_GB,
                 **KONFIG_BDD3[a["konfig"]])
    alg = BDD3(I, cfg, job / "lauf")
    out = alg.laufe()
    if a.get("orakel_staende"):
        import numpy as np

        cuts = alg.master.cuts
        np.savez_compressed(job / "cuts.npz", s=[c.s for c in cuts],
                            a=[float(not c.zulaessigkeit) for c in cuts],
                            b=np.asarray([-c.lam for c in cuts]).reshape(len(cuts), I.A),
                            rhs=[c.L for c in cuts])
        from fmcnd.wechsel import speichere_staende
        speichere_staende(job, out["varianten"].values(), aus_bdd3=True)
    e = out["ende"]
    baum = out.get("baum") or {}
    geloest = e["gap"] is not None and e["gap"] <= cfg.ziel_gap + 1e-12
    return dict(verfahren="bdd3", variante=cfg.variante, konfig=a["konfig"], konfig_voll=asdict(cfg),
                status="gap_erreicht" if geloest else str(baum.get("status", out["ende_wurzel"])),
                zeit=e["zeit"], lb=e["LB"], ub=e["UB"], luecke=e["gap"], geloest=geloest,
                wurzel=out["varianten"], ende_wurzel=out["ende_wurzel"], knoten=baum.get("knoten"),
                zaehler=out["zaehler"])


def rls(a: dict, job: Path) -> dict:
    from fmcnd.rls_wirt import InstanzF, rls as rls_lauf
    ic = InstanzF.laden(a["instanz"])
    k = KONFIG_RLS[a["konfig"]]
    e = rls_lauf(ic, zeit=float(a["zeit"]), ziel=float(a.get("ziel", 0.01)), ordner=job, seed=int(a["seed"]), **k)
    if a.get("orakel_staende"):
        from fmcnd.wechsel import speichere_staende
        speichere_staende(job, e["verlauf"], offset=e["aufbauzeit"])
    (job / "rls.json").write_text(json.dumps(e, indent=1, default=float), encoding="utf-8")
    b = e["bnc"]
    ub = b["ub_exakt"]
    lb = b["schranke"]
    luecke = (ub - lb) / abs(ub) if ub not in (None, float("inf")) else None
    return dict(verfahren="rls", konfig=a["konfig"], konfig_cl=e["konfig"],
                status="gap_erreicht" if b["optimal"] else f"gurobi_{b['status']}", zeit=e["gesamtzeit"],
                lb=lb, ub=ub, luecke=luecke, geloest=bool(b["optimal"]),
                wurzel=dict(lb=e["wurzel_lb"], zeit=e["wurzel_zeit"], lp=e["lp_schranke"], runden=e["runden"],
                            abbruch=e["abbruch"]),
                knoten=b["knoten"], bnc_zeit=b["zeit"], n_cuts=e["n_cuts"], n_zul=e["n_zul"])


def nlrb(a: dict, job: Path) -> dict:
    from fmcnd.nlrb import lauf
    from fmcnd.rls_wirt import InstanzF

    k = KONFIG_RLS[a["konfig"]]
    return lauf(InstanzF.laden(a["instanz"]), Path(a["modell"]), job, float(a["zeit"]),
                K=k["K"], delta=k["delta"], seed=int(a["seed"]), orakel_staende=a.get("orakel_staende", False))


def lernspur(a: dict, job: Path) -> dict:
    from fmcnd.training import sammeln
    return sammeln(a, job)


def orakel_wechsel(a: dict, job: Path) -> dict:
    from fmcnd.wechsel import replay
    return replay(a, job)


def main() -> None:
    job = Path(sys.argv[1]).resolve()
    a = json.loads((job / "auftrag.json").read_text(encoding="utf-8"))
    import gurobipy
    t0 = time.time()
    status = {"start": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
              "python": sys.version.split()[0]}
    try:
        erg = {"ef": ef, "bdd3": bdd3, "rls": rls, "nlrb": nlrb, "lernspur": lernspur, "orakel_wechsel": orakel_wechsel}[a["verfahren"]](a, job)
        erg.update(instanz=a["instanz"], seed=a.get("seed"))
        (job / "ergebnis.json").write_text(json.dumps(erg, indent=1, default=float), encoding="utf-8")
        status["ok"] = True
    except Exception as exc:
        status["ok"] = False
        status["fehler"] = repr(exc)
        status["trace"] = traceback.format_exc()
        raise
    finally:
        status["wandzeit_s"] = time.time() - t0
        status["peak_rss_mib"] = _rss_mib()
        (job / "status.json").write_text(json.dumps(status, indent=1), encoding="utf-8")


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    main()
