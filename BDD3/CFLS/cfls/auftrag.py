"""Einen Auftrag ausführen: python -m cfls.auftrag <jobordner>

auftrag.json: {"verfahren": "bdd3" | "rls" | "nlrb", "instanz": "cap101", "seed": 0, "arm": Name im Paket,
  bdd3: "konfig": "K1" | "K2" | "K3", "ressourcen": "paper_root" | "paper_full" | "smoke_original";
  rls:  "zeit": s, "ziel": 0.01, "K": 10, "delta": 0.5;
  nlrb: "zeit": s, "ziel": 0.01, "modell": {"netz_art": "szen0", "modell": Pfad relativ zu BDD3/CFLS} oder null
        (null = Orakel-Vorschlag, nur Speicherprobe und Rauchtest)}
- bdd3: BDD3 (Rahmaniani et al. 2020) mit `bdd3_cfls`, Konfiguration nach KONFIG, Lauf in <job>/lauf/.
- rls:  RLS (Chen & Luedtke 2022) im Nachbau-Kern mit dem CFL-S-Wirt (`cfls.wirt`), dann B&C.
- nlrb: NLrb (Bauform C) im selben Kern bis zur Paper-Regel, dann B&C.
Ergebnis: ergebnis.json (verdichtet, gleiche Felder für beide), status.json (ok, fehler, wandzeit, gurobi).
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

CFLS = Path(__file__).resolve().parents[1]
BDD3 = CFLS.parent
for _p in (CFLS, BDD3 / "PROX", BDD3 / "SSLP"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

# Konfigurationen der Wahl in Stufe A (today/plan-cfls-replikation.md, Abschnitt 4)
KONFIG = {
    "K1": dict(method="core", e1=None, e2=True, e3=None, delta0=1e-3),              # Wirt bisher (PROX pur)
    "K2": dict(method="bdd3_extensions", e1=None, e2=None, e3=None, delta0=1e-2),     # wörtlich (Paper §5)
    "K3": dict(method="bdd3_extensions", e1=None, e2=None, e3=None, delta0=1e-3),    # wörtlich bis auf δ₀
}
SPEICHER_GB = 8.0          # Gurobi SoftMemLimit (BDD3-Standard 2 GB reicht für 10-h-Bäume nicht sicher)


def _gap(opt: float | None, wert: float | None) -> float | None:
    if opt is None or wert is None:
        return None
    return 100.0 * abs(wert - opt) / abs(opt)


def bdd3(a: dict, job: Path) -> dict:
    from bdd3_cfls.algorithm import BDD3Solver
    from bdd3_cfls.cli import _quiet_gurobi, load_any
    from bdd3_cfls.results import Config
    _quiet_gurobi()
    k = dict(KONFIG[a["konfig"]])
    inst, manifest, ref = load_any(a["instanz"])
    cfg = Config.build(k.pop("method"), a["ressourcen"], e1=k.pop("e1"), e2=k.pop("e2"), e3=k.pop("e3"),
                       seed=int(a["seed"]), soft_mem_gb=SPEICHER_GB, erfassung=False, **k)
    if "budget_rauch" in a:
        from dataclasses import replace
        zeit = float(a["budget_rauch"])
        cfg = replace(cfg, resources=replace(cfg.resources, total_seconds=zeit, root_seconds=zeit / 2))
    solver = BDD3Solver(inst, cfg, out_dir=job / "lauf", data_manifest=manifest, reference=ref)
    solver.run()
    s = json.loads((solver.log.dir / "summary.json").read_text(encoding="utf-8"))
    o = s.get("orakel") or {}
    wv = s.get("wurzel_varianten") or {}
    return dict(verfahren="bdd3", konfig=a["konfig"], profil=s.get("profile"), delta0=cfg.delta0,
                status=s["status"], zeit=s["elapsed_seconds"], lb=s["lb_global"], ub=s["ub"], luecke=s["gap"],
                optimum=o.get("optimum"), gap_lb_orakel=o.get("gap_lb_prozent"), gap_ub_orakel=o.get("gap_ub_prozent"),
                geloest=s["status"] == "gap_reached", wurzel=wv, lb_wurzel=s.get("lb_root"), ub_wurzel=s.get("ub_root"),
                laufordner=str(solver.log.dir.relative_to(job)), peak_rss_mib=s.get("peak_rss_mib"))


def kern(a: dict, job: Path) -> dict:
    """RLS oder NLrb im Nachbau-Kern (CFL-S-Wirt), dann B&C. Felder: rls: K, delta; nlrb: modell (None = Orakel)."""
    from bdd3_cfls.orakel import load_orakel
    from cfls import wirt
    ic = wirt.InstanzCFLS.laden(a["instanz"])
    gemein = dict(zeit=float(a["zeit"]), ziel=float(a.get("ziel", 0.01)), ordner=job, seed=int(a["seed"]))
    if a["verfahren"] == "rls":
        e = wirt.rls(ic, K=int(a.get("K", 10)), delta=float(a.get("delta", 0.5)), **gemein)
    else:
        m = a.get("modell")
        if m is not None:
            m = dict(m, modell=str((CFLS / m["modell"]).resolve()))
        e = wirt.nlrb(ic, a["instanz"], modell=m, **gemein)
    (job / "kern.json").write_text(json.dumps(e, indent=1, default=float), encoding="utf-8")
    try:
        opt = load_orakel(ic.roh).value
    except Exception:            # synthetische Instanzen haben kein Referenzzertifikat und kein Orakel
        opt = None
    b = e["bnc"]
    ub = b["ub_exakt"]
    geloest = bool(math.isfinite(ub) and math.isfinite(b["schranke"])
                   and abs(ub - b["schranke"]) <= gemein["ziel"] * abs(ub) + 1e-7)
    lb = b["schranke"]
    return dict(verfahren=a["verfahren"], konfig=e["konfig"], arm=a.get("arm"),
                status="gap_reached" if geloest else f"gurobi_{b['status']}",
                zeit=e["gesamtzeit"], lb=lb, ub=ub, luecke=(ub - lb) / abs(ub) if ub not in (None, float("inf")) else None,
                optimum=opt, gap_lb_orakel=_gap(opt, lb), gap_ub_orakel=_gap(opt, ub), geloest=geloest,
                wurzel=dict(lb=e["wurzel_lb"], zeit_s=e["wurzel_zeit"], gap_lb_prozent=_gap(opt, e["wurzel_lb"]),
                            lp=e["lp_schranke"], lp_zeit=e["lp_zeit"], gap_lp_prozent=_gap(opt, e["lp_schranke"]),
                            runden=e["runden"], abbruch=e["abbruch"]),
                knoten=b["knoten"], bnc_zeit=b["zeit"], n_cuts=e["n_cuts"], vorschlag=e.get("vorschlag"),
                peak_rss_mib=_rss())


def _rss() -> float:
    from bdd3_cfls.results import peak_rss_mib
    return peak_rss_mib()


def main() -> None:
    job = Path(sys.argv[1]).resolve()
    a = json.loads((job / "auftrag.json").read_text(encoding="utf-8"))
    import gurobipy
    t0 = time.time()
    status = {"start": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "gurobi": ".".join(map(str, gurobipy.gurobi.version())),
              "python": sys.version.split()[0]}
    try:
        g_erw = a.get("gurobi_major")
        if g_erw is None:
            if gurobipy.gurobi.version()[:3] != (10, 0, 3):
                raise RuntimeError("CFL-S-Paket benötigt Gurobi 10.0.3")
        elif gurobipy.gurobi.version()[0] != int(g_erw):
            raise RuntimeError(f"CFL-S-Paket benötigt Gurobi {g_erw}.x (gefunden {gurobipy.gurobi.version()[:3]})")
        if a["verfahren"] == "wechsel":
            from cfls.wechsel import rechnen
            erg = rechnen(a, job)
        else:
            erg = {"bdd3": bdd3, "rls": kern, "nlrb": kern}[a["verfahren"]](a, job)
        erg.update(instanz=a["instanz"], seed=a["seed"])
        (job / "ergebnis.json").write_text(json.dumps(erg, indent=1, default=float), encoding="utf-8")
        status["ok"] = True
    except Exception as exc:
        status["ok"] = False
        status["fehler"] = repr(exc)
        status["trace"] = traceback.format_exc()
        raise
    finally:
        status["wandzeit_s"] = time.time() - t0
        (job / "status.json").write_text(json.dumps(status, indent=1), encoding="utf-8")


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    main()
