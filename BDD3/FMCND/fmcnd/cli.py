"""Lauf: python -m fmcnd.cli r04 5 [--variante BDD3] [--zeit 3600] [--gesamt 3600] [--korrelation 0] [--szenarien 16]"""
import argparse
import json
import time
from pathlib import Path

from .algorithmus import BDD3, Konfig
from .daten import laden


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("netz"); ap.add_argument("verhaeltnis", type=int)
    ap.add_argument("--variante", default="BDD3"); ap.add_argument("--zeit", type=float, default=3600)
    ap.add_argument("--gesamt", type=float, default=None); ap.add_argument("--korrelation", default="0")
    ap.add_argument("--szenarien", type=int, default=16); ap.add_argument("--ohne-e1", action="store_true")
    ap.add_argument("--ohne-e2", action="store_true"); ap.add_argument("--ordner", default="ergebnisse/laeufe")
    a = ap.parse_args()
    I = laden(a.netz, a.verhaeltnis, a.korrelation, a.szenarien)
    cfg = Konfig(variante=a.variante, zeit_wurzel=a.zeit, zeit_gesamt=a.gesamt or a.zeit, e1=not a.ohne_e1,
                 e2=not a.ohne_e2)
    ordner = Path(a.ordner) / f"{time.strftime('%Y%m%d-%H%M%S')}_{I.name}_{a.variante}"
    out = BDD3(I, cfg, ordner).laufe()
    print(json.dumps({"instanz": I.name, "varianten": out["varianten"], "ende": out["ende"],
                      "zaehler": out["zaehler"]}, indent=1))


if __name__ == "__main__":
    main()
