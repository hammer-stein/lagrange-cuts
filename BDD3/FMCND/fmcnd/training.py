"""U-B-Training der Bauform C für FMCND über die gemeinsame Kette `netz_sslp.kette` (Regeln wie SSLP, 22.12.2026).

Problemeigen sind nur die Lernmenge L, die Prüfinstanzen und der Bezugspunkt y* (EF-Optimum, Paket-Aufträge `ef`).
"""
from __future__ import annotations

import json
from pathlib import Path

from .paket import L
from .rls_wirt import InstanzF

# Eine Validierungsinstanz je Netz, alle aus L.
VALID = tuple(n for n in L if ".9-c0.6-" in n)


def sammeln(a, job: Path) -> dict:
    """Ein Lernpfad als Paket-Auftrag (`verfahren = lernspur`); die Kette ruft dasselbe `nlrb_daten.pfad_job`."""
    from netz_sslp.nlrb_daten import pfad_job

    pfad_job(job)
    if not (job / "zustaende.npz").is_file():
        raise RuntimeError("Die Oracle-Sammlung lieferte keine Zustände")
    return json.loads((job / "fertig.json").read_text(encoding="utf-8"))


def trainieren(suite: Path, torch_python: str, parallel: int, rauch: bool = False) -> dict:
    from netz_sslp import kette
    from .paket import ausfuehren, fertig, _job, lesen

    namen = list(L)
    valid = VALID
    if rauch:
        namen, valid = namen[:2], (namen[0],)
    referenzen = [_job(suite / "S3_ef" / n, dict(verfahren="ef", instanz=n, zeit=7200)) for n in namen]
    ausfuehren(referenzen, parallel, suite / "lauf.log")
    if not all(map(fertig, referenzen)):
        raise RuntimeError("S3: EF-Referenzen fehlen")
    ef = {e["instanz"]: e for e in lesen(suite / "S3_ef")}

    def optimum(name):
        e = ef[name]
        if not e["optimal"] or e["y"] is None:
            raise RuntimeError(f"S3: EF-Referenz ohne nachgewiesene Lösung für {name}")
        return InstanzF.laden(name), e["y"]

    modelle = kette.kette(suite / ("S3_training_rauch" if rauch else "S3_training"), namen, valid, optimum, "fmcnd",
                          torch_python, parallel, zeit=60.0 if rauch else kette.ZEIT_PFAD, rauch=rauch)
    return {s: m["modell"] for s, m in modelle.items()}
