"""Merkmale für die Ridge-Regression (RIDGE_PLAN.md), ein Code-Pfad für Offline-Daten und NLrb online.

Je Zustand (Szenario s am Anker x̂ mit θ̂_s) eine Matrix m × F: eine Zeile je Anlage j, gemeinsame Gewichte über die
Anlagen (m wechselt je Instanz). Globale Merkmale des Zustands stehen in jeder Zeile gleich. Skalierung wie das Ziel:
sk = m / max(|θ̂_s|, 1), Größen in Zielfunktionseinheiten gehen als slog(Wert · sk) ein (Ziel: slog(λ · sk)).

Familien:
- A Szenariodaten (Instanz + Szenario, online kostenlos);
- B Rekurs-LP bei x̂ (ein LP je Szenario; Duale = Benders-Steigung λ̂);
- C Anker und Schranken;
- D Verlauf, nur aus echten Lagrange-Cuts: letzte Steigung desselben Szenarios, Mittel der Steigungen, die am
  selben Anker schon für andere Szenarien eingefügt wurden. Nie aus eigenen Vorschlägen.
Instanzweit konstante Merkmale knapp: nur log m (und c_j, das je Anlage verschieden ist).

Code-Vorzeichen wie überall in netz_sslp: λ = −π/π0, Cut θ_s >= Q*_s(−λ, 1) + λᵀx.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# (Name, Familie, je Anlage?)  Reihenfolge = Spalten von X
SPALTEN: list[tuple[str, str, bool]] = [
    ("a_erl", "A", True), ("a_netto", "A", True), ("a_bed", "A", True), ("a_best", "A", True), ("a_kost", "A", True),
    ("a_anw", "A", False), ("a_bed_mittel", "A", False),
    ("b_dual", "B", True), ("b_last", "B", True), ("b_ueber", "B", True), ("b_bind", "B", True), ("b_erl", "B", True),
    ("b_dual_mittel", "B", False),
    ("c_x", "C", True), ("c_bruch", "C", True),
    ("c_runde", "C", False), ("c_theta", "C", False), ("c_qlp", "C", False), ("c_luecke", "C", False),
    ("c_logm", "C", False),
    ("d_prev", "D", True), ("d_mit", "D", True),
    ("d_prev_da", "D", False), ("d_nmit", "D", False), ("d_prev_mittel", "D", False), ("d_mit_mittel", "D", False),
]
NAMEN = [n for n, _, _ in SPALTEN]
FAMILIE = np.array([f for _, f, _ in SPALTEN])


def slog(v):
    return np.sign(v) * np.log1p(np.abs(v))


def islog(u):
    return np.sign(u) * np.expm1(np.abs(u))


def skala(m: int, theta: float) -> float:
    return m / max(abs(float(theta)), 1.0)


@dataclass
class LPInfo:
    """Rekurs-LP des Szenarios bei x̂."""
    wert: float              # Q_s^LP(x̂)
    lam: np.ndarray          # Benders-Steigung g = u · Dual der Kapazitätszeile (Code-Vorzeichen λ̂)
    last: np.ndarray         # Σ_i d_ij y_ij
    ueber: np.ndarray        # y0_j
    bind: np.ndarray         # Kapazitätszeile straff (0/1)
    erl: np.ndarray          # Σ_i q_ij y_ij


def lp_bei(sz, x: np.ndarray) -> LPInfo:
    """Rekurs-LP von `sz` (sslp_wirte.modell.Szenario) bei x lösen und auslesen. Variablenfolge wie `_rekursteil`:
    y (n×m, zeilenweise), dann y0 (m)."""
    inst = sz.inst
    m, n = inst.m, inst.n
    wert, _, g = sz.benders(np.asarray(x, float))
    v = np.asarray(sz.lp.getAttr("X", sz.lp.getVars()), float)
    y = v[: n * m].reshape(n, m)
    y0 = v[n * m: n * m + m]
    slack = np.asarray(sz.lp.getAttr("Slack", sz.lp_kap), float)
    return LPInfo(wert=float(wert), lam=np.asarray(g, float), last=(inst.d * y).sum(0), ueber=y0,
                  bind=(np.abs(slack) <= 1e-7).astype(float), erl=(inst.q * y).sum(0))


def szenario_merkmale(inst, s: int) -> tuple[np.ndarray, np.ndarray]:
    """Familie A ohne Skalierung: je Anlage (Erlös, Netto-Erlös, Bedarf/u, Anteil „beste Anlage“, c_j) und global
    (Anteil anwesender Kunden, mittlerer Bedarf/u). Hängt nur von Instanz und s ab (online einmal je Szenario)."""
    h = np.asarray(inst.h[:, s], float)
    q, d, q0 = np.asarray(inst.q, float), np.asarray(inst.d, float), np.asarray(inst.q0, float)
    erl = (h[:, None] * q).sum(0)
    netto = (h[:, None] * np.maximum(q - d * q0[None, :], 0.0)).sum(0)
    bed = (h[:, None] * d).sum(0) / inst.u
    beste = np.zeros(inst.m)
    if h.sum() > 0:
        np.add.at(beste, np.argmax(q, 1)[h > 0], 1.0)
        beste /= h.sum()
    je = np.column_stack([erl, netto, bed, beste, np.asarray(inst.c, float)])
    return je, np.array([h.mean(), bed.mean()])


def merkmale(inst, s: int, x: np.ndarray, theta: float, runde: int, lp: LPInfo,
             prev: np.ndarray | None, mit: np.ndarray | None, n_mit: int,
             szen: tuple[np.ndarray, np.ndarray] | None = None) -> np.ndarray:
    """X (m × F) eines Zustands. prev / mit = None, wenn es (noch) keinen echten Lagrange-Cut gibt."""
    m = inst.m
    x = np.asarray(x, float)
    sk = skala(m, theta)
    je_a, gl_a = szen if szen is not None else szenario_merkmale(inst, s)
    a = np.column_stack([slog(je_a[:, 0] * sk), slog(je_a[:, 1] * sk), je_a[:, 2], je_a[:, 3], slog(je_a[:, 4] * sk)])
    b_dual = slog(lp.lam * sk)
    b = np.column_stack([b_dual, lp.last / inst.u, lp.ueber / inst.u, lp.bind, slog(lp.erl * sk)])
    c = np.column_stack([x, np.minimum(x, 1.0 - x)])
    prev_da = prev is not None and np.all(np.isfinite(prev))
    mit_da = mit is not None and n_mit > 0 and np.all(np.isfinite(mit))
    dp = slog(np.asarray(prev, float) * sk) if prev_da else np.zeros(m)
    dm = slog(np.asarray(mit, float) * sk) if mit_da else np.zeros(m)
    glob = [gl_a[0], gl_a[1], b_dual.mean(),
            np.log1p(runde), slog(theta), slog(lp.wert * sk / m), slog((lp.wert - theta) / max(abs(theta), 1.0)),
            np.log(m),
            float(prev_da), np.log1p(n_mit if mit_da else 0), dp.mean(), dm.mean()]
    g = np.tile(np.asarray(glob, float), (m, 1))
    # Spalten in der Reihenfolge von SPALTEN
    X = np.column_stack([a, g[:, 0:2], b, g[:, 2:3], c, g[:, 3:8], dp, dm, g[:, 8:12]])
    assert X.shape[1] == len(SPALTEN)
    return X


def familien_spalten(familien: str) -> np.ndarray:
    """Spaltenindizes der gewählten Familien, z. B. "ABCD" oder "C"."""
    return np.flatnonzero(np.isin(FAMILIE, list(familien)))
