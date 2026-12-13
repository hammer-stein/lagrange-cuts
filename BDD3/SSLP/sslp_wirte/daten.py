"""SSLP-Instanzen im Format von Chen & Luedtke (2022) laden und nach ihrem Schema erzeugen.

Notation nach C&L: x ∈ {0,1}^m erste Stufe (Server an Standort j), Szenario s mit Kunden i = 1..n,
y_ij ∈ {0,1} (Kunde i an Standort j), y0_j >= 0 (Überlauf). Wert des Szenarios
    Q_s(x) = min  Σ_j q0_j y0_j − Σ_ij q_ij y_ij
             s.t. Σ_i d_ij y_ij − y0_j <= u x_j      (Kapazität, Kopplung)
                  Σ_j y_ij = h_i^s                     (Kunde i anwesend, h ∈ {0,1})
Gesamtproblem min c^T x + Σ_s p_s Q_s(x). Q_s ist negativ (Erlöse als negative Kosten).

Dateiformat (8 Zeilen): [m, n, S] / c / q (n×m, Zeilen mit '; ') / q0 / d (n×m) / u / h (n×S) / p.
Wie bei C&L werden Vektoren und Matrizen als float32 gelesen, u als Python-float ([K1] in README).
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
INSTANZORDNER = SSLP / "daten" / "chen_luedtke" / "Instances" / "sslp"

GROESSEN = [(20, 100), (30, 70), (40, 50), (50, 40)]
INSTANZEN = [f"sslp{k}_{m}_{n}_{s}" for (m, n) in GROESSEN for s in (50, 200) for k in (1, 2, 3)]


@dataclass(frozen=True)
class Instanz:
    name: str
    m: int                 # Variablen der ersten Stufe (Standorte)
    n: int                 # Kunden
    S: int                 # Szenarien
    c: np.ndarray          # (m,)   Kosten erste Stufe
    q: np.ndarray          # (n, m) Erlös q_ij
    q0: np.ndarray         # (m,)   Überlaufkosten
    d: np.ndarray          # (n, m) Bedarf d_ij
    u: float               # Kapazität je Server
    h: np.ndarray          # (n, S) Anwesenheit h_i^s
    p: np.ndarray          # (S,)   Wahrscheinlichkeiten

    def szenario_untergrenze(self, s: int) -> float:
        """Untergrenze von Q_s (wie ScenLB bei C&L): jeder anwesende Kunde bringt höchstens max_j q_ij."""
        return float(-(self.q.max(axis=1) * self.h[:, s]).sum())


def _vek(zeile: str, typ=np.float32) -> np.ndarray:
    return np.asarray(ast.literal_eval(zeile.strip()), dtype=typ)


def _mtx(zeile: str) -> np.ndarray:
    zeilen = zeile.strip().strip("][").split("; ")
    return np.asarray([z.split(" ") for z in zeilen], dtype=np.float32)


def laden(name: str, ordner: Path | None = None) -> Instanz:
    """Instanz `name` (z. B. sslp1_50_40_50) aus dem C&L-Ordner laden; Werte float32 → float64. Erzeugte Instanzen
    gen<seed>_<m>_<n>_<S> werden nachgebaut (wie `vorversuch_netz.erfassung.instanz`, 13.12.2026)."""
    if name.startswith("gen") and ordner is None:
        seed, m, n, S = (int(v) for v in name[3:].split("_"))
        return erzeugen(m, n, S, seed=seed)
    pfad = (ordner or INSTANZORDNER) / f"{name}.txt"
    z = pfad.read_text().splitlines()
    m, n, S = (int(v) for v in _vek(z[0], np.int32))
    f64 = lambda a: a.astype(np.float64)
    inst = Instanz(name=name, m=m, n=n, S=S, c=f64(_vek(z[1])), q=f64(_mtx(z[2])), q0=f64(_vek(z[3])),
                   d=f64(_mtx(z[4])), u=float(z[5]), h=f64(_mtx(z[6])), p=f64(_vek(z[7])))
    assert inst.q.shape == (n, m) and inst.d.shape == (n, m) and inst.h.shape == (n, S)
    assert inst.c.shape == (m,) and inst.q0.shape == (m,) and inst.p.shape == (S,)
    return inst


def erzeugen(m: int, n: int, S: int, seed: int, name: str | None = None) -> Instanz:
    """Neue Instanz nach dem Schema von C&L (§5.1, geprüft an ihren Dateien):
    c ~ U{40..80}, d = q ~ U{0..25}, q0 = 1000, h ~ Bernoulli(½), p = 1/S, u = 1,5·Σ_ij d_ij / m
    (die Dateien enthalten den Faktor 1,5, das Paper nicht). Werte wie beim Laden über float32."""
    rng = np.random.default_rng(seed)
    c = rng.integers(40, 81, size=m)
    d = rng.integers(0, 26, size=(n, m))
    h = rng.integers(0, 2, size=(n, S))
    f = lambda a: np.asarray(a, dtype=np.float32).astype(np.float64)
    return Instanz(name=name or f"gen{seed}_{m}_{n}_{S}", m=m, n=n, S=S, c=f(c), q=f(d), q0=f(np.full(m, 1000.0)),
                   d=f(d), u=1.5 * float(d.sum()) / m, h=f(h), p=f(np.full(S, 1.0 / S)))
