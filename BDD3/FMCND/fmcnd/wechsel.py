"""Orakel-Wechsel durch erneutes B&C an gespeicherten Wurzelständen."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from .rls_wirt import InstanzF, Master, Szenario, FZustand, branch_and_cut, kern


def speichere_staende(job: Path, verlauf, offset=0.0, aus_bdd3=False) -> None:
    staende = {}
    for e in verlauf:
        if e["n_cuts"] > 0 and math.isfinite(e["zeit"]):
            staende.setdefault(e["n_cuts"], dict(n=e["n_cuts"], zeit=e["zeit"] + offset,
                                                lb=e["LB" if aus_bdd3 else "lb"]))
    (job / "staende.json").write_text(json.dumps(list(staende.values())), encoding="utf-8")


def replay(a: dict, job: Path) -> dict:
    quelle = Path(a["quelle"])
    ic = InstanzF.laden(a["instanz"])
    staende = json.loads((quelle / "staende.json").read_text(encoding="utf-8"))
    src = json.loads((quelle / "ergebnis.json").read_text(encoding="utf-8"))
    kappe = float(a["zeit"])
    paper = min(float(src["zeit"]), kappe) if src["geloest"] else kappe
    messungen = []
    with kern.umgebung(1) as env, np.load(quelle / "cuts.npz") as cuts:
        szen = [Szenario(ic, s, env) for s in range(ic.S)]

        def messen(st, limit):
            ms = Master(ic, env)
            with ms.md as md:
                if src["verfahren"] == "bdd3":
                    md.setAttr("LB", ms.theta, [0.0] * ic.S)
                for i in range(st["n"]):
                    lhs = float(cuts["a"][i]) * ms.theta[int(cuts["s"][i])] + kern._lin(cuts["b"][i], ms.x)
                    md.addLConstr(lhs, ">=", float(cuts["rhs"][i]))
                lp = ms.loesen()[0]
                if not math.isclose(lp, st["lb"], rel_tol=1e-6, abs_tol=1e-6):
                    raise RuntimeError(f"Orakel-Wechsel: Stand {st['n']} hat LB {lp}, erwartet {st['lb']}")
                z = FZustand(ic, env, ms, szen)
                return branch_and_cut(z, limit, log=str(job / f"bnc_{st['n']}_{len(messungen)}.log"))

        best = min(kappe, 1.5 * paper)
        sieger = None
        for st in sorted(staende, key=lambda x: x["zeit"], reverse=True):
            if st["zeit"] + 1 >= best:
                continue
            b = messen(st, best - st["zeit"])
            t = st["zeit"] + b["zeit"]
            messungen.append(dict(n=st["n"], zeit=t, geloest=b["optimal"]))
            if b["optimal"] and t < best:
                best, sieger = t, st
        if sieger is not None:
            b = messen(sieger, kappe - sieger["zeit"])
            t = sieger["zeit"] + b["zeit"]
            messungen.append(dict(n=sieger["n"], zeit=t, geloest=b["optimal"], nachmessung=True))
        else:
            t, b = kappe, dict(optimal=False)
    return dict(verfahren="orakel_wechsel", zeit=min(paper, t if b["optimal"] else kappe),
                geloest=bool(src["geloest"] or b["optimal"]), messungen=messungen)
