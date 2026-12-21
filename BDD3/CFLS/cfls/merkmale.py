"""Merkmale Kern A–D für CFL-S (Rezept S3b, Plan `today/plan-cfls-replikation.md` §8.2), Gegenstück zu
`netz_sslp.ridge_merkmale` mit **denselben 26 Spalten in derselben Reihenfolge und Familie**, damit Netz (Bauform C),
Training und Online-Code unverändert bleiben. Familien C (Anker, Schranken) und D (Verlauf) sind wörtlich übernommen;
neu gefasst sind nur A (Szenariodaten) und B (Rekurs-LP bei x̂). Eine Zeile je Standort i (Variable der ersten Stufe).

Skalierung wie bei SSLP: sk = m / max(|θ̂_s|, 1), Kostengrößen gehen als slog(Wert · sk) ein, Anteile unskaliert.

| Spalte | SSLP | CFL-S (je Standort i, Szenario s, Nachfrage d_sj, Kosten c_ij, Fixkosten f_i, Kapazität u_i) |
|---|---|---|
| a_erl | Erlös Σ h q | Ersparnis Σ_j d_sj · max(c̄_j − c_ij, 0), c̄_j = Mittel über i (Kosten, slog·sk) |
| a_netto | Netto-Erlös | Ersparnis − f_i (Kosten, slog·sk) |
| a_bed | Bedarf/u | u_i / D_s (Kapazität relativ zur Nachfrage des Szenarios) |
| a_best | Anteil „beste Anlage“ | Nachfrageanteil der Kunden, für die i am billigsten ist |
| a_kost | c_j | f_i (Kosten, slog·sk) |
| a_anw (global) | Anteil anwesender Kunden | D_s / D_max |
| a_bed_mittel (global) | mittlerer Bedarf/u | D_s / Σ_i u_i |
| b_dual | Benders-Steigung | Benders-Steigung u_i · Dual der Kapazitätszeile (slog·sk) |
| b_last | Last/u | Σ_j y_ij / u_i |
| b_ueber | Überlauf y0/u | freie Kapazität (u_i x̂_i − Σ_j y_ij) / u_i |
| b_bind | Kapazität straff | Kapazität straff (0/1) |
| b_erl | Erlös Σ q y | Transportkosten Σ_j c_ij y_ij (slog·sk) |
| b_dual_mittel, C, D | – | wie SSLP |
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from netz_sslp.ridge_merkmale import SPALTEN, skala, slog

NAMEN = [n for n, _, _ in SPALTEN]


@dataclass
class LPInfo:
    """Transport-LP des Szenarios bei x̂ (Felder wie `ridge_merkmale.LPInfo`)."""
    wert: float
    lam: np.ndarray          # Benders-Steigung g_i = u_i · Dual (Code-Vorzeichen wie der Kern)
    last: np.ndarray         # Σ_j y_ij
    ueber: np.ndarray        # freie Kapazität u_i x̂_i − Σ_j y_ij
    bind: np.ndarray         # Kapazitätszeile straff (0/1)
    erl: np.ndarray          # Σ_j c_ij y_ij


def lp_bei(sz, x: np.ndarray) -> LPInfo:
    """Transport-LP von `sz` (`cfls.wirt.Szenario`) bei x lösen und auslesen; Variablenfolge y_ij mit k = i·m_K + j."""
    I = sz.inst.roh
    n, mk = I.n, I.m
    x = np.asarray(x, float)
    wert, _, g = sz.benders(x)
    y = np.asarray(sz.lp.getAttr("X", sz.lp.getVars()), float)[: n * mk].reshape(n, mk)
    slack = np.asarray(sz.lp.getAttr("Slack", sz.lp_kap), float)
    last = y.sum(1)
    return LPInfo(wert=float(wert), lam=np.asarray(g, float), last=last, ueber=np.asarray(I.u, float) * x - last,
                  bind=(np.abs(slack) <= 1e-7).astype(float), erl=(np.asarray(I.c, float) * y).sum(1))


def szenario_merkmale(inst, s: int) -> tuple[np.ndarray, np.ndarray]:
    """Familie A ohne Skalierung: je Standort (Ersparnis, Netto, u_i/D_s, Anteil billigster, f_i), global
    (D_s/D_max, D_s/Σu). Hängt nur von Instanz und s ab."""
    I = inst.roh
    d = np.asarray(I.d[s], float)                 # Nachfrage je Kunde
    c = np.asarray(I.c, float)                    # (n, m_K)
    u, f = np.asarray(I.u, float), np.asarray(I.f, float)
    D = max(float(d.sum()), 1e-12)
    ersp = (np.maximum(c.mean(0)[None, :] - c, 0.0) * d[None, :]).sum(1)
    beste = np.zeros(I.n)
    np.add.at(beste, np.argmin(c, 0), d)
    je = np.column_stack([ersp, ersp - f, u / D, beste / D, f])
    return je, np.array([D / float(I.D_max), D / float(u.sum())])


def merkmale(inst, s: int, x: np.ndarray, theta: float, runde: int, lp: LPInfo,
             prev: np.ndarray | None, mit: np.ndarray | None, n_mit: int,
             szen: tuple[np.ndarray, np.ndarray] | None = None) -> np.ndarray:
    """X (m × 26) eines Zustands, Spalten wie `ridge_merkmale.SPALTEN`. prev / mit = None ohne echten Lagrange-Cut."""
    m = inst.m
    u = np.asarray(inst.roh.u, float)
    x = np.asarray(x, float)
    sk = skala(m, theta)
    je_a, gl_a = szen if szen is not None else szenario_merkmale(inst, s)
    a = np.column_stack([slog(je_a[:, 0] * sk), slog(je_a[:, 1] * sk), je_a[:, 2], je_a[:, 3], slog(je_a[:, 4] * sk)])
    b_dual = slog(lp.lam * sk)
    b = np.column_stack([b_dual, lp.last / u, lp.ueber / u, lp.bind, slog(lp.erl * sk)])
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
    X = np.column_stack([a, g[:, 0:2], b, g[:, 2:3], c, g[:, 3:8], dp, dm, g[:, 8:12]])
    assert X.shape[1] == len(SPALTEN)
    return X
