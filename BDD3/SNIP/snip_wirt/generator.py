"""Frische SNIP-Instanzen für S3 (Lernen, Prüfen) und S4 (Test), im Dateiformat von C&L (`Instances/SNIP`).

Regel (vorab festgelegt, 19.12.2026):
- Graph, Sensorkanten D und Szenarien (Start, Ziel, p) wie die veröffentlichten Instanzen (alle fünf haben dieselbe
  Topologie, `Scenarios.txt` ist gemeinsam); Kantenfolge wie `instance0`.
- r neu gezogen wie im veröffentlichten Satz: r_a ~ U(0,3; 0,6) auf D, r_a ~ U(0,5; 1,0) auf A \\ D außer den Kanten
  mit r = 1 (Zuläufe zu den Senken, in allen fünf Instanzen gleich), sechs Nachkommastellen. Spalte 4 von `int_` (q
  nur für snipno 1, hier ohne Bedeutung) = r · U(0,2; 1,0).
- q = 0,1 r (snipno 3), Budgets b ∈ {30, 50, 70, 90} wie die Fokusinstanzen.
- π̄ je Instanz aus den eigenen r berechnet (zuverlässigster Weg ohne Sensoren) und als `psi_reformat.txt` im
  Instanzordner abgelegt; das ist das mathematisch korrekte SNIP (die Literaturdatei passt nur zu instance0).
- Mengen getrennt nach Saat: Lernen 101–108, Prüfen 201–204, Test 301–308 (je Saat ein Budget, reihum 30/50/70/90).
  Ergänzt 26.12.2026: Probe 205–212 (nur Potenzialprobe in Teil 1 von Paket C, zusammen mit Prüfen 12 Instanzen).
  Die Testinstanzen werden in S0 erzeugt und gehasht, aber vor S4 von keinem Verfahren gerechnet.

Aufruf (aus BDD3/SNIP): python -m snip_wirt.generator [--pruefen]
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from snip_wirt.wirt import BUDGETS, CL_DATEN, FRISCH, _datenzeilen, laden

MENGEN = {"lernen": range(101, 113), "pruefen": range(201, 205), "test": range(301, 309),
          "probe": range(205, 213)}       # 26.12.2026: nur Potenzialprobe (Teil 1), mit E zusammen 12
NL = "\r\r\n"                                     # Zeilenende wie die C&L-Dateien


def name(saat: int) -> str:
    return f"g{saat}_{BUDGETS[saat % len(BUDGETS)]}"


def instanzen(menge: str) -> list[str]:
    return [name(g) for g in MENGEN[menge]]


def _zeilen(pfad: Path) -> list[list[str]]:
    return [line.strip("\n").split("\t\t") for line in _datenzeilen(pfad)]


def _schreiben(pfad: Path, zeilen: list[str]) -> None:
    pfad.write_bytes(NL.join(zeilen).encode())


def erzeugen(saat: int, ziel: Path = FRISCH) -> Path:
    """Instanzordner `<ziel>/g<saat>` mit nonint_/int_g<saat>.txt, Scenarios.txt, psi_reformat.txt."""
    rng = np.random.default_rng(saat)
    basis = f"g{saat}"
    o = ziel / basis
    o.mkdir(parents=True, exist_ok=True)
    nonint = _zeilen(CL_DATEN / "nonint_instance0.txt")
    intd = _zeilen(CL_DATEN / "int_instance0.txt")
    zn = []
    for z in nonint:
        zn.append(f"{z[0]}\t\t{z[1]}\t\t1" if float(z[2]) == 1.0 else f"{z[0]}\t\t{z[1]}\t\t{rng.uniform(0.5, 1.0):.6f}")
    zi = []
    for z in intd:
        r = rng.uniform(0.3, 0.6)
        zi.append(f"{z[0]}\t\t{z[1]}\t\t{r:.6f}\t\t{float(f'{r:.6f}') * rng.uniform(0.2, 1.0):.6f}")
    _schreiben(o / f"nonint_{basis}.txt", zn)
    _schreiben(o / f"int_{basis}.txt", zi)
    (o / "Scenarios.txt").write_bytes((CL_DATEN / "Scenarios.txt").read_bytes())
    inst = laden(f"{basis}_30", psi="berechnet", ordner=o)
    zeilen = [" ".join(repr(float(v)) for v in zeile) for zeile in inst.psi]
    (o / "psi_reformat.txt").write_bytes("\n".join(zeilen).encode())
    return o


def klein(ziel: Path, saat: int, N: int = 24, n_kanten: int = 70, nD: int = 14, starts: int = 4,
          ziele: int = 2) -> str:
    """Kleinstinstanz im C&L-Format für Tests (Sekunden): Kette 1 → … → N sichert Erreichbarkeit, Ziele sind die
    letzten Knoten. Gibt den Basisnamen zurück (Ordner `ziel`, Budget wählt der Aufrufer)."""
    rng = np.random.default_rng(saat)
    kanten = {(i, i + 1) for i in range(1, N)}
    while len(kanten) < n_kanten:
        i, j = (int(v) for v in rng.integers(1, N + 1, 2))
        if i != j:
            kanten.add((i, j))
    kanten = sorted(kanten)
    rng.shuffle(kanten)
    basis = f"k{saat}"
    ziel.mkdir(parents=True, exist_ok=True)
    _schreiben(ziel / f"int_{basis}.txt",
               [f"{i}\t\t{j}\t\t{rng.uniform(0.3, 0.6):.6f}\t\t{rng.uniform(0.1, 0.3):.6f}" for i, j in kanten[:nD]])
    _schreiben(ziel / f"nonint_{basis}.txt", [f"{i}\t\t{j}\t\t{rng.uniform(0.5, 1.0):.6f}" for i, j in kanten[nD:]])
    paare = [(int(u), N - t) for u in rng.choice(np.arange(1, N - ziele), starts, replace=False) for t in range(ziele)]
    p = rng.uniform(0.5, 1.5, len(paare))
    p /= p.sum()
    (ziel / "Scenarios.txt").write_bytes("\n".join(f"{u}\t{v}\t{float(w)!r}" for (u, v), w in zip(paare, p)).encode())
    inst = laden(f"{basis}_1", psi="berechnet", ordner=ziel)
    (ziel / "psi_reformat.txt").write_bytes("\n".join(" ".join(repr(float(v)) for v in z) for z in inst.psi).encode())
    return basis


def sha(o: Path) -> dict:
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(o.iterdir()) if f.is_file()}


def alle(ziel: Path = FRISCH) -> dict:
    ziel.mkdir(parents=True, exist_ok=True)
    man = {"regel": __doc__.split("Regel")[1].split("Aufruf")[0].strip(), "mengen": {}, "dateien": {}}
    for menge, saaten in MENGEN.items():
        man["mengen"][menge] = [name(g) for g in saaten]
        for g in saaten:
            o = erzeugen(g, ziel)
            man["dateien"][o.name] = sha(o)
    (ziel / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
    return man


def ergaenzen(ziel: Path = FRISCH) -> list[str]:
    """Mengen aus MENGEN, die im Manifest fehlen, erzeugen und eintragen; vorhandene Instanzen und Hashes bleiben
    unberührt (26.12.2026: Menge `probe`). Rückgabe: die ergänzten Mengen."""
    pfad = ziel / "manifest.json"
    man = json.loads(pfad.read_text(encoding="utf-8"))
    neu = [m for m in MENGEN if m not in man["mengen"]]
    for menge in neu:
        man["mengen"][menge] = [name(g) for g in MENGEN[menge]]
        for g in MENGEN[menge]:
            o = erzeugen(g, ziel)
            man["dateien"][o.name] = sha(o)
    if neu:
        pfad.write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
    return neu


def pruefen(ziel: Path = FRISCH) -> list[str]:
    """Hashes gegen `manifest.json`; leer = in Ordnung."""
    man = json.loads((ziel / "manifest.json").read_text(encoding="utf-8"))
    fehler = []
    for basis, soll in man["dateien"].items():
        ist = sha(ziel / basis) if (ziel / basis).exists() else {}
        if ist != soll:
            fehler.append(basis)
    return fehler


def ordner_von(name_: str) -> Path | None:
    """Instanzordner einer frischen Instanz (`g<saat>_<b>`, Kleinstinstanz `k<saat>_<b>` aus `klein`), None für die
    C&L-Daten."""
    return FRISCH / name_.rsplit("_", 1)[0] if name_.startswith(("g", "k")) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pruefen", action="store_true")
    a = ap.parse_args()
    if a.pruefen:
        f = pruefen()
        print("frische Instanzen:", "in Ordnung" if not f else f"abweichend {f}")
        raise SystemExit(1 if f else 0)
    man = alle()
    print({k: len(v) for k, v in man["mengen"].items()}, "→", FRISCH)


if __name__ == "__main__":
    main()
