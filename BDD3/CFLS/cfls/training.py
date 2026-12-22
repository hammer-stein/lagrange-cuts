"""U-B-Training Bauform C für CFL-S über die gemeinsame Kette `netz_sslp.kette` (Regeln wie SSLP, 22.12.2026).

Problemeigen: Lernmenge L (Block 2), Prüfinstanzen, Bezugspunkt y* (Bodur-Orakel/EF mit Gegenprobe)."""
from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path

import numpy as np

from cfls import wirt
from cfls.paket import urteil
from cfls.stufen import MENGEN, _schreibe

SSLP = wirt.BDD3 / "SSLP"
VALID = ("cap101-b2", "cap111-b2", "cap121-b2", "cap131-b2")


def optimum(name, aus):
    """Bezugspunkt y* (Bodur-Orakel oder EF, 1 h) mit Transport-Gegenprobe; Rückgabe (Instanz, y*)."""
    from bdd3_cfls.orakel import solve_extensive_form, load_orakel

    aus.mkdir(parents=True, exist_ok=True)
    ic = wirt.InstanzCFLS.laden(name)
    o = load_orakel(ic.roh)
    if o.value is None or o.y is None:
        o, _ = solve_extensive_form(ic.roh, 3600, threads=1, logfile=str(aus / f"{name}.log"))
    if o.value is None or o.y is None:
        raise RuntimeError(f"{name}: kein nachgewiesenes Optimum für U-B")
    env = wirt.kern.umgebung(1)
    try:
        y = np.asarray(o.y, float)
        q = []
        for s in range(ic.S):
            sz = ic.szenario(s, env)
            q.append(sz.rekurs_exakt(y))
            sz.lagr.dispose()
            sz.lp.dispose()
        wert = float(ic.c @ y + ic.p @ q)
        if not np.isclose(wert, o.value, rtol=1e-7, atol=1e-6):
            raise RuntimeError(f"{name}: Optimum stimmt nicht mit Transport-Gegenprobe überein")
    finally:
        env.dispose()
    return ic, y


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("suite", type=Path)
    p.add_argument("--torch-python", required=True, type=Path)
    p.add_argument("--parallel", type=int, default=16)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--rauch", action="store_true", help="Eine Runde auf zwei Kleinstinstanzen")
    a = p.parse_args()
    suite = a.suite.resolve()
    py = os.path.abspath(a.torch_python)
    import gurobipy as gp
    if gp.gurobi.version()[:3] != (10, 0, 3):
        raise SystemExit("Trainingstreiber braucht Gurobi 10.0.3")
    subprocess.run([py, "-c", "import torch, numpy"], check=True)
    from netz_sslp import kette
    namen, valid = list(MENGEN["L"]), VALID
    if a.rauch:
        suite = suite / "Training_Rauch"
        suite.mkdir(exist_ok=True)
        namen = ["synthetic_n6_m8_S4_seed3", "synthetic_n5_m7_S5_seed9"]
        valid = tuple(namen[:1])
    try:
        modelle = kette.kette(suite, namen, valid, lambda n: optimum(n, suite / "L_ef"), "CFLS", py, a.parallel,
                              a.threads, zeit=15 if a.rauch else kette.ZEIT_PFAD, rauch=a.rauch)
        if a.rauch:
            _schreibe(suite / "netze_rauch.json", dict(modell=modelle["1"]["modell"], netz_art="szen0"))
            urteil(suite, "Rauchtraining", "ok")
            return
        urteil(suite, "S3c", "ok modelle.json")
    except Exception as exc:
        urteil(suite, "S3c", f"halt {exc}")
        raise


if __name__ == "__main__":
    main()
