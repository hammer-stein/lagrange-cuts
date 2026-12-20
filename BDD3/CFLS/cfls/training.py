"""CFL-S-Datenadapter für die U-B-Trainingskette aus SSLP."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from cfls import wirt
from cfls.paket import urteil
from cfls.stufen import MENGEN, _schreibe

SSLP = wirt.BDD3 / "SSLP"
VALID = ("cap101-b2", "cap111-b2", "cap121-b2", "cap131-b2")


def erfassen(raw, namen, parallel, zeit):
    def einzeln(name):
        job = raw / name
        job.mkdir(parents=True, exist_ok=True)
        if (job / "fertig.json").exists() and (job / "zustaende.npz").exists():
            return
        _schreibe(job / "auftrag.json", dict(instanz=name, zeit=zeit, orakel_pool=1))
        with (job / "stdout.log").open("a", encoding="utf-8") as log:
            subprocess.run([sys.executable, "-m", "netz_sslp.nlrb_daten", "job", str(job)],
                           cwd=SSLP, stdout=log, stderr=subprocess.STDOUT, check=True)

    with ThreadPoolExecutor(parallel) as pool:
        list(pool.map(einzeln, namen))


def packen(raw, daten, namen):
    from netz_sslp.ridge_merkmale import skala, slog
    from netz_sslp.ridge_online import e7

    M = max(wirt.InstanzCFLS.laden(n).m for n in namen)
    teile = []
    for ii, name in enumerate(namen):
        with np.load(raw / name / "zustaende.npz") as b:
            if not bool(b["fertig"]):
                raise ValueError(f"{name}: unvollständiger Pfad")
            m, S = int(b["m"]), int(b["S"])
            th, r, nm = b["theta"], b["runde"], b["n_master"]
            lb = {}
            for rr, wert in zip(r, b["master_wert"]):
                lb.setdefault(int(rr), float(wert))
            sk = np.array([skala(m, x) for x in th])
            F = np.zeros((len(th), M, 31), np.float32)
            F[:, :m, :26] = b["X"]
            F[:, :m, 28:] = [e7(lb, rr, nn, S, m) for rr, nn in zip(r, nm)]
            pad = lambda x: np.pad(x, ((0, 0), (0, M - m)))
            teile.append(dict(F=F, U=pad(slog(b["lam_stern"] * sk[:, None])), x=pad(b["x"]),
                              m=np.full(len(th), m), inst=np.full(len(th), ii), s=b["s"], runde=r,
                              n_master=nm, theta=th, sk=sk, idx=np.arange(len(th))))
    A = {k: np.concatenate([t[k] for t in teile]) for k in teile[0]}
    if not np.isfinite(A["F"]).all() or not np.isfinite(A["U"]).all():
        raise ValueError("Nicht endliche Eingaben im Trainingsdatensatz")
    _, grp = np.unique(np.column_stack([A["inst"], A["runde"], A["n_master"]]), axis=0, return_inverse=True)
    daten.mkdir(exist_ok=True)
    # Der gemeinsame Loader erwartet Graphfelder. Bauform C verwendet sie nicht.
    np.savez(daten / "daten.npz", **A, grp=grp.reshape(-1), namen=np.asarray(namen),
             faltung=np.arange(len(namen)) % 3, E=np.empty(0), C=np.empty(0), n_kunden=np.zeros(len(namen)))


def optima(aus, namen):
    from bdd3_cfls.orakel import solve_extensive_form, load_orakel

    aus.mkdir(exist_ok=True)
    for name in namen:
        pfad = aus / f"{name}.npz"
        if pfad.exists():
            continue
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
        np.savez(pfad, x=y[None, :], idx=np.arange(ic.S), h=q)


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
    from netz_sslp import bauform as bf, nacht_t as nt
    namen, valid = list(MENGEN["L"]), VALID
    if a.rauch:
        suite = suite / "Training_Rauch"
        suite.mkdir(exist_ok=True)
        namen = ["synthetic_n6_m8_S4_seed3", "synthetic_n5_m7_S5_seed9"]
        valid = tuple(namen[:1])
    raw, daten, optimum = (suite / n for n in ("L_pfade", "L_daten", "L_optima"))
    os.environ.update(CFLS_TRAIN_DATA=str(raw), CFLS_TRAIN_OPT=str(optimum),
                      CFLS_TRAIN_VALID=",".join(valid), PYTHONUTF8="1")
    try:
        erfassen(raw, namen, a.parallel, 15 if a.rauch else 3600)
        optima(optimum, namen)
        packen(raw, daten, namen)
        marker = suite / "training_ordner.json"
        if marker.exists():
            lauf = Path(json.loads(marker.read_text(encoding="utf-8"))["pfad"])
        else:
            nt.NACHT = suite
            lauf = nt.vorbereiten(daten, "CFLS_UB", a.parallel)
            (lauf / "online").mkdir(exist_ok=True)
            meta = nt._meta(lauf)
            with np.load(daten / "daten.npz") as d:
                train = ~np.isin(d["inst"], [namen.index(n) for n in valid])
                kappen = {f: min(8.0, float(np.max(np.abs(d["U"][maske]))))
                          for f, maske in (("-1", train), ("-2", np.ones(len(train), bool)))}
            start = {}
            for f, kappe in kappen.items():
                ziel = lauf / f"kappe_F{f}.npz"
                np.savez(ziel, meta_umax=kappe)
                start[f] = str(ziel)
            meta.update(start=start, nachschaerfen=1500)
            nt._json(lauf / "meta.json", meta)
            _schreibe(marker, dict(pfad=str(lauf)))
        nt.daten_h(lauf)
        if not bf.zwilling(lauf)["ok"]:
            raise RuntimeError("Online-/Offline-Merkmalsprüfung gescheitert")
        kurz = dict(r_min=1, r_max=1, r_verl=1, epochen=1, scharf=8, saaten=(1,)) if a.rauch else {}
        bf.koepfe(lauf, py, a.parallel, a.threads, varianten=["C"], **kurz)
        pruefung = bf.pruefe_koepfe(lauf)
        if a.rauch:
            if not pruefung["C1"]["T7"]:
                raise RuntimeError("Rauchtest: NumPy-/Torch-Abgleich gescheitert")
            name = bf._kopf("C", 1, -2)
            pfad = lauf / "netze_rauch.json"
            _schreibe(pfad, dict(modell=str(lauf / "modelle" / f"{name}.npz"), netz_art="szen0"))
            urteil(suite, "Rauchtraining", "ok")
            return
        modelle = {}
        for saat in (1, 2, 3):
            info = pruefung[f"C{saat}"]
            if not info["hart_ok"]:
                raise RuntimeError(f"Bauform C, Saat {saat}: T2/T7 gescheitert")
            name = bf._kopf("C", saat, -2)
            modelle[str(saat)] = dict(netz_art="szen0", modell=str(lauf / "modelle" / f"{name}.npz"))
        _schreibe(suite / "modelle.json", modelle)
        urteil(suite, "S3c", "ok modelle.json")
    except Exception as exc:
        urteil(suite, "S3c", f"halt {exc}")
        raise


if __name__ == "__main__":
    main()
