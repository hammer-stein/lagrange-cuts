"""Orakel-Wechsel auf archivierten CFL-S-Wurzelpfaden."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from cfls import wirt


def staende(erg, S, n):
    aus = {}
    bearbeitet, grenze = 0, S
    aufbau = erg["aufbauzeit"]
    for zeile in erg["verlauf"]:
        bearbeitet += zeile["szenarien"]
        if erg["verfahren"] == "RLS" or bearbeitet >= grenze:
            i = zeile["n_cuts"]
            aus.setdefault(i, dict(n=i, zeit=aufbau + zeile["zeit"], lb=zeile["lb"]))
            grenze = (bearbeitet // S + 1) * S
    # Den tatsächlich benutzten Wechselpunkt immer frisch nachmessen.
    ende = dict(n=n, zeit=erg["wurzel_zeit"], lb=erg["wurzel_lb"], paper=True)
    aus.pop(n, None)
    return [ende, *aus.values()]


def rechnen(a, job: Path):
    quelle = Path(a["quelle"])
    erg = json.loads((quelle / "kern.json").read_text(encoding="utf-8"))
    ic = wirt.InstanzCFLS.laden(a["instanz"])
    with np.load(quelle / "cuts.npz", allow_pickle=False) as f:
        cuts = {k: f[k] for k in ("s", "a", "b", "rhs")}
    n = len(cuts["s"])
    plan = staende(erg, ic.S, n)
    if any(not (0 <= st["n"] <= n) for st in plan):
        raise ValueError("Schnittpräfix außerhalb des Archivs")
    kappe = float(a["zeit"])
    ergebnisse = []
    for st in plan:
        rest = kappe - st["zeit"]
        if rest <= 0:
            ergebnisse.append(dict(st, geloest=False, uebersprungen=True))
            continue
        env = wirt.kern.umgebung(1)
        master = wirt.Master(ic, env)
        szen = []
        try:
            for j in range(st["n"]):
                master.cut_einfuegen(int(cuts["s"][j]), cuts["a"][j], cuts["b"][j], cuts["rhs"][j])
            lb, _, _ = master.loesen()
            if not np.isclose(lb, st["lb"], rtol=1e-6, atol=1e-6):
                raise RuntimeError(f"Schnittpräfix {st['n']}: LP {lb} statt {st['lb']}")
            szen = [ic.szenario(s, env) for s in range(ic.S)]
            z = wirt.Zustand(inst=ic, env=env, master=master, szen=szen,
                             steigungen=[[] for _ in range(ic.S)])
            b = wirt.branch_and_cut(z, rest, ziel=a["ziel"], log=str(job / f"bnc_{st['n']}.log"))
            ub, lb = b["ub_exakt"], b["schranke"]
            gesamt = st["zeit"] + b["zeit"]
            ok = bool(np.isfinite(ub) and np.isfinite(lb)
                      and abs(ub - lb) <= a["ziel"] * abs(ub) + 1e-7 and gesamt <= kappe + 1e-6)
            ergebnisse.append(dict(st, geloest=ok, gesamt=gesamt, bnc=b))
            if ok:
                kappe = min(kappe, gesamt)
        finally:
            master.md.dispose()
            for sz in szen:
                sz.lagr.dispose()
                sz.lp.dispose()
            env.dispose()
    beste = min((st for st in ergebnisse if st["geloest"]), key=lambda st: st["gesamt"], default=None)
    return dict(arm=a["arm"], verfahren="wechsel", zeit=beste["gesamt"] if beste else a["zeit"],
                geloest=beste is not None, bester_stand=beste, staende=ergebnisse)
