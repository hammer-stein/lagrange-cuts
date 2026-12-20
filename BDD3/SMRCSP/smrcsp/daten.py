"""SMRCSP-Instanzen nach Deng & Xie (arXiv 2411.01229 v2, Abschnitt 5.1).

Zweistufige Ablaufplanung mit mehreren Ressourcen (Keller & Bayraksan, IIE Trans. 2010):
bekannte Jobs J werden in der ersten Stufe eingeplant (x_jt), Kapazitätserweiterung in den Perioden 1..T0 (z_tk);
Bietjobs J_B werden je Szenario angenommen (a_b^s), in der zweiten Stufe eingeplant (y_bt), Erweiterung u_tk in
T0+1..T+T0. Alle Variablen binär, Kapazitätserweiterung über Big-M = (|J|+|J_B|)·T.

Generator wie bei Deng & Xie; Annahmen, wo das Paper schweigt, stehen in ANNAHMEN und im README.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

ANNAHMEN = {
    "K": "Zahl der Ressourcenklassen bei Deng & Xie nicht angegeben; Standard 3 (vorläufig, bis Keller & Bayraksan vorliegt)",
    "rho": "ρ ~ U[0,5; 1,2] einmal je Ressourcenklasse k gezogen (Paper: ohne Index)",
    "T0": "T0 = ceil(0,25·T) (Paper: '⌈0.25T0⌉', als ⌈0,25·T⌉ gelesen)",
    "R_k": "Mittelwerte p̄, r̄_k über die gezogenen Daten der Instanz; R_k nicht gerundet",
}


@dataclass
class Instanz:
    name: str
    T: int
    T0: int
    K: int
    p: list[int]            # Bearbeitungszeit der bekannten Jobs
    pB: list[int]           # Bearbeitungszeit der Bietjobs
    r: list[list[int]]      # r[j][k]
    rB: list[list[int]]     # rB[b][k]
    b: list[int]            # Erweiterungskosten je Klasse
    R: list[float]          # Kapazität je Klasse
    a: list[list[int]]      # a[s][b] Annahme des Bietjobs b in Szenario s
    saat: int
    annahmen: dict

    # --- abgeleitete Größen -------------------------------------------------------------------------------------
    @property
    def nJ(self) -> int:
        return len(self.p)

    @property
    def nB(self) -> int:
        return len(self.pB)

    @property
    def N(self) -> int:
        return len(self.a)

    @property
    def M(self) -> float:
        return float((self.nJ + self.nB) * self.T)

    def fenster(self, j: int) -> range:
        """Startperioden des bekannten Jobs j: 1..T-p_j+1."""
        return range(1, self.T - self.p[j] + 2)

    def fensterB(self, b: int) -> range:
        """Startperioden des Bietjobs b: T0+1..T+T0-p_b+1."""
        return range(self.T0 + 1, self.T + self.T0 - self.pB[b] + 2)

    def S(self, j: int, t: int) -> range:
        """Startzeiten τ des Jobs j, bei denen er in Periode t läuft."""
        return range(max(1, t - self.p[j] + 1), min(t, self.T - self.p[j] + 1) + 1)

    def SB(self, b: int, t: int) -> range:
        return range(max(self.T0 + 1, t - self.pB[b] + 1), min(t, self.T + self.T0 - self.pB[b] + 1) + 1)

    def x_index(self) -> list[tuple[int, int]]:
        return [(j, t) for j in range(self.nJ) for t in self.fenster(j)]

    def z_index(self) -> list[tuple[int, int]]:
        return [(t, k) for t in range(1, self.T0 + 1) for k in range(self.K)]

    def y_index(self) -> list[tuple[int, int]]:
        return [(b, t) for b in range(self.nB) for t in self.fensterB(b)]

    def u_index(self) -> list[tuple[int, int]]:
        return [(t, k) for t in range(self.T0 + 1, self.T + self.T0 + 1) for k in range(self.K)]

    def kosten_x(self, j: int, t: int) -> float:
        return float(t + self.p[j] - 1)          # Fertigstellungszeit

    def kosten_y(self, b: int, t: int) -> float:
        return float(t + self.pB[b] - 1)

    def rekurs_untergrenze(self, s: int) -> float:
        """Q_s ≥ Σ_b a_b^s · min_t c_bt (frühester Start, keine Erweiterung)."""
        return float(sum(self.a[s][b] * (self.T0 + self.pB[b]) for b in range(self.nB)))

    # --- Ein-/Ausgabe ---------------------------------------------------------------------------------------------
    def speichern(self, pfad: Path) -> None:
        pfad.write_text(json.dumps(asdict(self)))

    @staticmethod
    def laden(pfad: Path) -> "Instanz":
        return Instanz(**json.loads(Path(pfad).read_text()))


def erzeugen(nJ: int, nB: int, T: int, N: int, saat: int, K: int = 3) -> Instanz:
    """Eine Instanz nach dem Schema von Deng & Xie."""
    rng = np.random.default_rng(saat)
    T0 = math.ceil(0.25 * T)
    p = rng.integers(1, T + 1, size=nJ)
    pB = rng.integers(1, T + 1, size=nB)
    r = rng.integers(1, 6, size=(nJ, K))
    rB = rng.integers(1, 6, size=(nB, K))
    b = rng.integers(10, 21, size=K)
    rho = rng.uniform(0.5, 1.2, size=K)
    pq, pqB = p.mean(), pB.mean()
    R = (pq * r.mean(axis=0) * nJ + 0.75 * pqB * rB.mean(axis=0) * nB) / ((T + T0) * rho)
    a = (rng.random(size=(N, nB)) < 0.75).astype(int)
    name = f"smrcsp_{nJ}_{nB}_{T}_{N}_k{K}_s{saat}"
    return Instanz(name=name, T=T, T0=T0, K=K, p=p.tolist(), pB=pB.tolist(), r=r.tolist(), rB=rB.tolist(),
                   b=b.tolist(), R=R.tolist(), a=a.tolist(), saat=saat, annahmen=ANNAHMEN)
