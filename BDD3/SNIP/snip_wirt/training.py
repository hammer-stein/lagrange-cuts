"""U-B-Training Bauform C für SNIP über die gemeinsame Kette `netz_sslp.kette` (Regeln wie SSLP, 22.12.2026).

Problemeigen: Lernmenge (Generator, `lernen`), Prüfinstanzen, Bezugspunkt y* (zertifizierter B&C von RLS*)."""
from __future__ import annotations

import argparse
from pathlib import Path

from snip_wirt import generator, wirt
from snip_wirt.paket import ZEIT, instanz, lesen, schreiben

VALID = ("g109", "g110", "g111", "g112")
LABEL_ZEIT = 3600


def optimum(name):
    """Bezugspunkt y*: zertifizierter B&C-Abschluss von RLS* auf der Lerninstanz; Rückgabe (Instanz, y*)."""
    I = instanz(name)
    e = wirt.rls(I, zeit=ZEIT)
    b = e["bnc"]
    if not b or not b["optimal"]:
        raise RuntimeError(f"Kein zertifizierter B&C-Abschluss für Trainingspunkt {name}")
    return I, b["x"]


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
        from netz_sslp import kette
        modelle = kette.kette(suite, generator.instanzen("lernen"), VALID, optimum, "SNIP",
                              str(a.torch_python.resolve()), a.parallel, zeit=LABEL_ZEIT)
        schreiben(suite / "modelle.json", {s: m["modell"] for s, m in modelle.items()})
        print("URTEIL S3_Training bereit")
    except Exception:
        print("URTEIL S3_Training halt", flush=True)
        raise


if __name__ == "__main__":
    main()
