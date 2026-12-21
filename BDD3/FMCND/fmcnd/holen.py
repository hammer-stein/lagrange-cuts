"""R-Instanzen und Szenarien aus dem öffentlichen BCompose-Repository holen und per SHA-256 prüfen.

Die Daten haben keine Lizenz und liegen deshalb nicht in unserem Repo; jeder Rechner holt sie selbst von der Quelle
(github.com/Ragheb2464/BCompose, Zweig mac_version, examples/interface_ND/data_files). Die Soll-Hashes stehen in
daten/sha256.json (auf dem Mac aus den dort geladenen Dateien erzeugt).

  python -m fmcnd.holen [--ziel daten/bcompose]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

FMCND = Path(__file__).resolve().parents[1]
QUELLE = "https://raw.githubusercontent.com/Ragheb2464/BCompose/mac_version/examples/interface_ND/data_files/"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--ziel", default=str(FMCND / "daten" / "bcompose"))
    a = p.parse_args()
    ziel = Path(a.ziel)
    soll = json.loads((FMCND / "daten" / "sha256.json").read_text(encoding="utf-8"))
    falsch = []
    for rel, h in sorted(soll.items()):
        datei = ziel / rel
        if datei.exists() and hashlib.sha256(datei.read_bytes()).hexdigest() == h:
            continue
        datei.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(QUELLE + rel, timeout=60) as r:
            daten = r.read()
        if hashlib.sha256(daten).hexdigest() != h:
            falsch.append(rel)
            continue
        datei.write_bytes(daten)
    print(f"{len(soll) - len(falsch)}/{len(soll)} Dateien mit richtigem SHA-256 in {ziel}")
    if falsch:
        print("FALSCHER SHA:", falsch[:10])
        sys.exit(1)


if __name__ == "__main__":
    main()
