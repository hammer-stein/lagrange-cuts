"""R-Instanzen (Crainic et al. 2001) mit Szenarien aus BCompose (Rahmaniani).

Format .dow wie BCompose `data.h`: Kopfzeile, dann |N| |A| |K|, je Kante 7 Zahlen
(Fuß, Kopf, Flusskosten, Kapazität, Fixkosten, 2 ungenutzte), je Gut Ursprung Ziel Nachfrage.
Szenariodatei: |S|, je Szenario Wahrscheinlichkeit und |K| Nachfragen (Betrag wird genutzt, wie BCompose).
Knoten werden 0-basiert gespeichert.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

DATEN = Path(__file__).resolve().parents[1] / "daten" / "bcompose"


@dataclass
class Instanz:
    name: str
    n_knoten: int
    fuss: np.ndarray       # (A,)
    kopf: np.ndarray       # (A,)
    flusskosten: np.ndarray  # (A,) gleiche Kosten für alle Güter
    kapazitaet: np.ndarray   # (A,)
    fixkosten: np.ndarray    # (A,)
    ursprung: np.ndarray   # (K,)
    ziel: np.ndarray       # (K,)
    nachfrage_det: np.ndarray  # (K,)
    p: np.ndarray          # (S,)
    d: np.ndarray          # (S, K)

    @property
    def A(self) -> int:
        return len(self.fuss)

    @property
    def K(self) -> int:
        return len(self.ursprung)

    @property
    def S(self) -> int:
        return len(self.p)


def lies_dow(pfad: Path):
    tok = pfad.read_text().split()
    assert tok[0] == "MULTIGEN.DAT:", tok[0]
    n, a, k = (int(t) for t in tok[1:4])
    kanten = np.array(tok[4:4 + 7 * a], dtype=float).reshape(a, 7)
    gueter = np.array(tok[4 + 7 * a:4 + 7 * a + 3 * k], dtype=float).reshape(k, 3)
    assert len(tok) == 4 + 7 * a + 3 * k, "unerwartete Dateilänge"
    return n, kanten, gueter


def lies_szenarien(pfad: Path, K: int):
    tok = pfad.read_text().split()
    S = int(tok[0])
    werte = np.array(tok[1:], dtype=float).reshape(S, K + 1)
    return werte[:, 0], np.abs(werte[:, 1:])


def laden(netz: str, verhaeltnis: int, korrelation: str = "0", szenarien: int = 16,
          ordner: Path = DATEN) -> Instanz:
    """netz z. B. 'r04'; verhaeltnis 1/3/5/7/9; korrelation '0','0.2',...,'0.8'; szenarien 16/32/64."""
    n, kanten, gueter = lies_dow(ordner / f"{netz}.{verhaeltnis}.dow")
    K = len(gueter)
    p, d = lies_szenarien(ordner / "scenarios" / f"{netz}-{korrelation}-{szenarien}", K)
    assert abs(p.sum() - 1) < 1e-6
    fuss = kanten[:, 0].astype(int) - 1
    kopf = kanten[:, 1].astype(int) - 1
    assert (fuss != kopf).all()
    assert len(set(zip(fuss, kopf))) == len(fuss), "doppelte Kante"
    return Instanz(
        name=f"{netz}.{verhaeltnis}-c{korrelation}-s{szenarien}", n_knoten=n,
        fuss=fuss, kopf=kopf, flusskosten=kanten[:, 2], kapazitaet=kanten[:, 3],
        fixkosten=kanten[:, 4], ursprung=gueter[:, 0].astype(int) - 1,
        ziel=gueter[:, 1].astype(int) - 1, nachfrage_det=gueter[:, 2], p=p, d=d)


def deterministisch(I: Instanz) -> Instanz:
    """Ein Szenario mit der Nachfrage aus der .dow-Datei (für Abgleich mit R-Literaturwerten)."""
    return Instanz(**{**I.__dict__, "name": I.name + "-det", "p": np.ones(1),
                      "d": I.nachfrage_det[None, :].copy()})
