"""Aufbereitung und U-B-Training der Bauform C mit der SSLP-Trainingsroutine."""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

from .paket import L
from .rls_wirt import InstanzF

# Eine Validierungsinstanz je Netz, alle aus L.
VALID = tuple(n for n in L if ".9-c0.6-" in n)


def sammeln(a, job: Path) -> dict:
    from netz_sslp.nlrb_daten import pfad_job

    pfad_job(job)
    if not (job / "zustaende.npz").is_file():
        raise RuntimeError("Die Oracle-Sammlung lieferte keine Zustände")
    return json.loads((job / "fertig.json").read_text(encoding="utf-8"))


def packen(lauf: Path, namen: list[str], quelle: Path) -> None:
    from netz_sslp.ridge_merkmale import skala, slog
    from netz_sslp.ridge_online import e7

    mmax = max(InstanzF.laden(n).m for n in namen)
    spalten = ("F", "U", "x", "m", "inst", "s", "runde", "n_master", "theta", "sk", "idx")
    daten = {k: [] for k in spalten}
    for i, n in enumerate(namen):
        with np.load(quelle / n / "zustaende.npz") as b:
            runden = {}
            for r, w in zip(b["runde"], b["master_wert"]):
                runden.setdefault(int(r), float(w))
            for j, x in enumerate(b["x"]):
                m, s = len(x), int(b["s"][j])
                r, ncut = int(b["runde"][j]), int(b["n_master"][j])
                theta = float(b["theta"][j])
                sk = skala(m, theta)
                f = np.zeros((mmax, 31), np.float32)
                f[:m, :26] = b["X"][j]
                f[:m, 28:] = e7(runden, r, ncut, int(b["S"]), m)
                u = np.pad(slog(b["lam_stern"][j] * sk), (0, mmax - m))
                werte = (f, u, np.pad(x, (0, mmax - m)), m, i, s, r, ncut, theta, sk, j)
                for k, v in zip(spalten, werte):
                    daten[k].append(v)
    daten = {k: np.asarray(v) for k, v in daten.items()}
    for k in ("F", "U", "x"):
        if not np.isfinite(daten[k]).all():
            raise ValueError(f"{k}: nichtendliche Trainingsdaten")
    _, gruppen = np.unique(np.column_stack([daten[k] for k in ("inst", "runde", "n_master")]),
                           axis=0, return_inverse=True)
    # Das Datenformat verlangt die Felder des GNN auch für szen0.
    np.savez_compressed(lauf / "daten.npz", **daten, grp=gruppen.ravel(), namen=namen,
                        faltung=np.arange(len(namen)) % 3, E=np.zeros((len(namen), 0, mmax, 2)),
                        C=np.zeros((len(namen), 0, 0, 3)), n_kunden=np.zeros(len(namen), int))


def trainieren(suite: Path, torch_python: str, parallel: int) -> dict:
    from netz_sslp import bauform, nacht2, nacht_t
    from .paket import ausfuehren, fertig, _job, lesen
    from .rls_wirt import Szenario
    from sslp_wirte.modell import umgebung

    quelle = suite / "S3_daten"
    jobs = [_job(quelle / n, dict(verfahren="lernspur", instanz=n, zeit=600, orakel_pool=1)) for n in L]
    referenzen = [_job(suite / "S3_ef" / n, dict(verfahren="ef", instanz=n, zeit=7200)) for n in L]
    ausfuehren(referenzen + jobs, parallel, suite / "lauf.log")
    if not all(map(fertig, referenzen + jobs)):
        raise RuntimeError("S3: Lernspuren oder EF-Referenzen fehlen")
    anchors = suite / "S3_anker"
    anchors.mkdir(exist_ok=True)
    env = umgebung(1)
    for result in lesen(suite / "S3_ef"):
        ic = InstanzF.laden(result["instanz"])
        if not result["optimal"] or result["y"] is None:
            raise RuntimeError(f"S3: EF-Referenz ohne nachgewiesene Lösung für {ic.name}")
        y = np.asarray(result["y"])
        h = []
        for s in range(ic.S):
            sz = Szenario(ic, s, env)
            h.append(sz.rekurs_exakt(y))
            for md in (sz.lp, sz.fe, sz.lagr):
                md.dispose()
        if not np.isfinite(h).all():
            raise RuntimeError(f"S3: Referenzpunkt unzulässig für {ic.name}")
        np.savez_compressed(anchors / f"{ic.name}.npz", x=y[None, :], idx=np.arange(ic.S), h=h)
    env.dispose()
    os.environ.update(CFLS_TRAIN_DATA=str(quelle), CFLS_TRAIN_OPT=str(anchors),
                      CFLS_TRAIN_VALID=",".join(VALID))
    daten = suite / "S3_training"
    daten.mkdir(exist_ok=True)
    packen(daten, L, quelle)
    lauf = nacht_t.vorbereiten(daten, "fmcnd_C", parallel)
    meta = nacht_t._meta(lauf)
    meta.update(zufallsstart_ohne_startdatei=True, nachschaerfen=913)
    nacht_t._json(lauf / "meta.json", meta)
    nacht_t.daten_h(lauf)
    bauform.zwilling(lauf)
    bauform.koepfe(lauf, torch_python, parallel, 1, varianten=["C"], saaten=(1, 2, 3))
    pruefung = bauform.pruefe_koepfe(lauf)
    modelle = {}
    for saat in (1, 2, 3):
        q = pruefung[f"C{saat}"]
        if not q["hart_ok"]:
            raise RuntimeError(f"S3: Bauform C Saat {saat} verfehlt T2 oder T7")
        modelle[str(saat)] = str(lauf / "modelle" / f"{bauform._kopf('C', saat, -2)}.npz")
    return modelle
