"""U-B-Training der Bauform C für FMCND über die gemeinsame Kette `netz_sslp.kette` (Regeln wie SSLP, 22.12.2026).

Problemeigen sind nur die Lernmenge L, die Prüfinstanzen, der Bezugspunkt y* (EF-Optimum, Aufträge `ef`) und die
Wirtsparameter der Lernpfade: K und δ von RLS* (Paket B: R2, K = 20), damit Lernpfad und NLrb online gleich rechnen
(24.12.2026; vorher liefen die Lernpfade mit dem Standard K = 10). Aufruf aus `fmcnd.paket_c gesamt`.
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


def trainieren(suite: Path, torch_python: str, parallel: int, namen: list[str] | None = None,
               valid: tuple[str, ...] = VALID, rauch: bool = False, konfig: dict | None = None,
               vor_training=None, ef_zeit: float = 7200.0, nur_daten: bool = False) -> dict:
    """EF-Referenzen auf L (y*), dann die Kette. Gibt {Saat: Modellpfad} zurück (auch `suite/modelle.json`); mit
    `nur_daten` (Teil 1) die Lerndaten bis zum Packen. Leere Lernpfade werden vermerkt und übersprungen (26.12.)."""
    from netz_sslp import kette
    from .paket import ausfuehren, fertig, _job, lesen

    namen = list(L) if namen is None else list(namen)
    referenzen = [_job(suite / "S3_ef" / n, dict(verfahren="ef", instanz=n, zeit=ef_zeit)) for n in namen]
    ausfuehren(referenzen, parallel, suite / "lauf.log")
    if not all(map(fertig, referenzen)):
        raise RuntimeError("S3: EF-Referenzen fehlen")
    ef = {e["instanz"]: e for e in lesen(suite / "S3_ef")}

    def optimum(name):
        e = ef[name]
        if not e["optimal"] or e["y"] is None:
            raise RuntimeError(f"S3: EF-Referenz ohne nachgewiesene Lösung für {name}")
        return InstanzF.laden(name), e["y"]

    modelle = kette.kette(suite / ("S3_training_rauch" if rauch else "S3_training"), namen, tuple(valid), optimum,
                          "fmcnd", torch_python, parallel, zeit=60.0 if rauch else kette.ZEIT_PFAD, rauch=rauch,
                          konfig=konfig, vor_training=vor_training, nur_daten=nur_daten, leer_ok=True,
                          orakel_ersatz=True)            # 30.12.2026: skalenfreie Suche + Ersatzweg wie der Orakel-Arm
    if nur_daten:
        return modelle                            # dict(daten, namen, leer): Teil 1 endet nach dem Packen
    return {s: m["modell"] for s, m in modelle.items()}
