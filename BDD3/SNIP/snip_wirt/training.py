"""Orakelzustände erfassen und Bauform C mit den SSLP-Trainingsroutinen trainieren."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from snip_wirt import generator, wirt
from snip_wirt.paket import SAATEN, ZEIT, instanz, lesen, schreiben

SSLP = wirt.SNIP.parent / "SSLP"
VALID = ("g109", "g110", "g111", "g112")
LABEL_ZEIT = 3600


def erfassen(suite, parallel):
    def einzel(name):
        ziel = suite / "zustaende" / name
        ziel.mkdir(parents=True, exist_ok=True)
        if not (ziel / "fertig.json").exists():
            schreiben(ziel / "auftrag.json", dict(instanz=name, zeit=LABEL_ZEIT, orakel_pool=1))
            with (ziel / "stdout.log").open("a", encoding="utf-8") as log:
                subprocess.run([sys.executable, "-m", "netz_sslp.nlrb_daten", "job", str(ziel)],
                               cwd=SSLP, stdout=log, stderr=subprocess.STDOUT, check=True)
        if not (ziel / "zustaende.npz").is_file():
            raise RuntimeError(f"Keine Orakelzustände für {name}")

    with ThreadPoolExecutor(parallel) as pool:
        list(pool.map(einzel, generator.instanzen("lernen")))


def opt_job(suite, name):
    from sslp_wirte.modell import umgebung

    pfad = suite / "optima" / f"{name}.npz"
    if pfad.exists():
        return
    I = instanz(name)
    e = wirt.rls(I, zeit=ZEIT)
    b = e["bnc"]
    if not b or not b["optimal"]:
        raise RuntimeError(f"Kein zertifizierter B&C-Abschluss für Trainingspunkt {name}")
    x = np.rint(b["x"])
    env = umgebung(1)
    lp = wirt.RekursLP(I, env)
    q = [lp.loesen(s, x)[0] for s in range(I.S)]
    tmp = pfad.with_suffix(".tmp.npz")
    np.savez(tmp, x=np.tile(x, (I.S, 1)), idx=np.arange(I.S), h=q)
    tmp.replace(pfad)


def trainingsdaten(suite):
    from netz_sslp.ridge_merkmale import skala, slog
    from netz_sslp.ridge_online import e7

    namen = generator.instanzen("lernen")
    teile = []
    for ii, name in enumerate(namen):
        with np.load(suite / "zustaende" / name / "zustaende.npz") as b:
            if not bool(b["fertig"]):
                raise RuntimeError(f"Unvollständige Zustände für {name}")
            lb = {}
            for r, v in zip(b["runde"], b["master_wert"]):
                lb.setdefault(int(r), float(v))
            m, S = int(b["m"]), int(b["S"])
            idx = np.flatnonzero(np.isfinite(b["lam_stern"]).all(axis=1) & np.isfinite(b["h_stern"]))
            if not len(idx):
                raise RuntimeError(f"Keine verwendbaren Labels für {name}")
            sk = np.array([skala(m, b["theta"][i]) for i in idx])
            features = [np.column_stack([b["X"][i], np.zeros((m, 2)),
                                         e7({q: v for q, v in lb.items() if q <= b["runde"][i]},
                                            int(b["runde"][i]), int(b["n_master"][i]), S, m)]) for i in idx]
            teil = {k: b[k][idx] for k in ("x", "s", "runde", "n_master", "theta")}
            teil.update(F=np.asarray(features, np.float32), U=slog(b["lam_stern"][idx] * sk[:, None]),
                        idx=idx, sk=sk, inst=np.full(len(idx), ii), m=np.full(len(idx), m))
            teile.append(teil)
    A = {k: np.concatenate([t[k] for t in teile]) for k in teile[0]}
    _, gruppen = np.unique(np.column_stack([A["inst"], A["runde"], A["n_master"]]), axis=0, return_inverse=True)
    A["grp"] = gruppen.ravel()
    ziel = suite / "lerndaten"
    ziel.mkdir(exist_ok=True)
    n = len(namen)
    # Der Loader erwartet diese Felder auch für das graphfreie szen0.
    np.savez_compressed(ziel / "daten.npz", **A, namen=namen, faltung=np.zeros(n, int),
                        E=np.empty((n, 0, A["F"].shape[1], 2)), C=np.empty((n, 0, 0, 3)),
                        n_kunden=np.zeros(n, int))
    return ziel


def trainieren(suite, parallel, torch_python):
    from netz_sslp import bauform, nacht_t as nt

    os.environ.update(CFLS_TRAIN_DATA=str(suite / "zustaende"), CFLS_TRAIN_OPT=str(suite / "optima"),
                      CFLS_TRAIN_VALID=",".join(VALID))
    daten = trainingsdaten(suite)
    zeiger = suite / "training.json"
    if zeiger.exists():
        lauf = Path(lesen(zeiger)["lauf"])
    else:
        lauf = nt.vorbereiten(daten, "SNIP_C", parallel)
        meta = lesen(lauf / "meta.json")
        probe = nt.zeitprobe(lauf, parallel)
        if not np.isfinite(probe["mittel"]) or probe["n"] == 0:
            raise RuntimeError("Keine gültige Zeitprobe für das Nachschärfen")
        nsch = nt.plan_haupt(lauf, parallel, 900, 14, 6)[0][1]
        meta.update(zufallsstart_ohne_startdatei=True, nachschaerfen=nsch)
        schreiben(lauf / "meta.json", meta)
        schreiben(zeiger, dict(lauf=str(lauf)))
    (lauf / "online").mkdir(exist_ok=True)
    # Der bestehende Zwilling prüft zusätzlich die Verlaufsspalten. C nutzt weiterhin nur daten.npz.
    nt.daten_h(lauf)
    if not bauform.zwilling(lauf)["ok"]:
        raise RuntimeError("Zwilling fehlgeschlagen")
    bauform.koepfe(lauf, torch_python, parallel, 1, varianten=["C"], saaten=(1, 2, 3))
    pruefung = bauform.pruefe_koepfe(lauf)
    modelle = {}
    for saat in SAATEN:
        k = pruefung[f"C{saat}"]
        if not k["T1"] or not k["T7"]:
            raise RuntimeError(f"Trainingsprüfung für Saat {saat} fehlgeschlagen")
        falte = -2 if k["hart_ok"] else -1
        modelle[saat] = str(lauf / "modelle" / f"{bauform._kopf('C', int(saat), falte)}.npz")
    schreiben(suite / "modelle.json", modelle)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    parser.add_argument("--k4", type=Path, required=True)
    parser.add_argument("--torch-python", type=Path, required=True)
    parser.add_argument("--parallel", type=int, default=4)
    a = parser.parse_args()
    suite = a.suite.resolve()
    try:
        ergebnisse = lesen(a.k4)
        erwartet = {f"instance0_{b}__{v}" for b in wirt.BUDGETS for v in ("bbc", "rstrmip20", "lbc")}
        if not erwartet.issubset(ergebnisse) or not all(ergebnisse[n]["ok"] for n in erwartet):
            raise RuntimeError("Vollständiger bestandener K4-Nachweis für R1 erforderlich")
        suite.mkdir(parents=True, exist_ok=True)
        manifest = wirt.FRISCH / "manifest.json"
        if not manifest.exists():
            generator.alle()
        soll = {m: generator.instanzen(m) for m in generator.MENGEN}
        if lesen(manifest)["mengen"] != soll:
            raise RuntimeError("Manifest enthält abweichende Lern-, Entwicklungs- oder Testmengen")
        fehler = generator.pruefen()
        if fehler:
            raise RuntimeError(f"Generator-Manifest: {fehler}")
        erfassen(suite, a.parallel)
        (suite / "optima").mkdir(exist_ok=True)
        with ThreadPoolExecutor(a.parallel) as pool:
            list(pool.map(lambda name: opt_job(suite, name), generator.instanzen("lernen")))
        trainieren(suite, a.parallel, str(a.torch_python.resolve()))
        print("URTEIL S3_Training bereit")
    except Exception:
        print("URTEIL S3_Training halt", flush=True)
        raise


if __name__ == "__main__":
    main()
