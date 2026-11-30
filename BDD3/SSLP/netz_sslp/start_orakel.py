"""Orakel-Labels starten (ORAKEL_LAUF.md), unter Windows, Linux und macOS gleich.

Aufruf aus dem Ordner SSLP mit dem Python der Umgebung .venv-g10:
  Windows:       .venv-g10\\Scripts\\python.exe netz_sslp\\start_orakel.py probe --parallel 16
  Linux/macOS:   .venv-g10/bin/python netz_sslp/start_orakel.py probe --parallel 16
Modi: probe (Kostenmessung, drei Varianten auf derselben Stichprobe), alle (Volllauf, α = 10·‖c‖₁, Beschluss
26.11.2026), spann (Spann-Tests auf den Labels des Volllaufs, spann_tests.py). Weitere Angaben (z. B. --stichprobe,
--instanzen, --ziel bzw. --je-instanz) gehen unverändert an das jeweilige Skript.
Protokoll: netz_sslp/orakel_labels/<modus>.log (bzw. im Ordner von --ziel).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

SSLP = Path(__file__).resolve().parents[1]
L, T = "netz_sslp.orakel_labels", "netz_sslp.spann_tests"
VARIANTEN = {
    "probe": [[L, "probe", "--stichprobe", "100", "--art", "voll", "--alpha-c", "10"],   # Hauptvariante
              [L, "probe", "--stichprobe", "100", "--art", "voll", "--alpha", "1"],      # Paper (Vergleich)
              [L, "probe", "--stichprobe", "100", "--art", "spann", "--alpha", "1"]],    # C&L-Spann (Vergleich)
    "alle": [[L, "alle", "--art", "voll", "--alpha-c", "10"]],
    "spann": [[T, "alle"]],
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=list(VARIANTEN))
    ap.add_argument("--parallel", type=int, default=4, help="parallele Einheiten, je 1 Kern")
    a, weiter = ap.parse_known_args()
    ziel = Path(weiter[weiter.index("--ziel") + 1]) if "--ziel" in weiter else SSLP / "netz_sslp" / "orakel_labels"
    ziel.mkdir(parents=True, exist_ok=True)
    log = ziel / f"{a.modus}.log"
    for v in VARIANTEN[a.modus]:
        befehl = [sys.executable, "-m", *v, "--parallel", str(a.parallel), *weiter]
        print(time.strftime("%H:%M:%S"), " ".join(v), "→", log, flush=True)
        with open(log, "a", encoding="utf-8") as fh:
            r = subprocess.run(befehl, cwd=SSLP, stdout=fh, stderr=subprocess.STDOUT,
                               env=os.environ | {"PYTHONUTF8": "1"})     # Windows: Protokoll als UTF-8
        if r.returncode != 0:
            sys.exit(f"Fehler (Rückgabe {r.returncode}), siehe {log}")
    print(time.strftime("%H:%M:%S"), "fertig", flush=True)


if __name__ == "__main__":
    main()
