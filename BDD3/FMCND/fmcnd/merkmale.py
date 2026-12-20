"""Kernmerkmale A–D je Kante. Zulässige Anker nutzen das Rekurs-LP.
Für unzulässige Anker liefert das Phase-1-LP Fluss, Steigung und Restnachfrage.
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
    I = sz.inst.roh
    ok, wert, _, g = sz.zulaessig(x)
    if ok:
        wert, _, g = sz.benders(x)
    md = sz.lp if ok else sz.fe
    fluss = np.asarray(md.getAttr("X", md.getVars())[: I.A * I.K]).reshape(I.A, I.K)
    last = fluss.sum(axis=1)
    frei = I.kapazitaet * x - last
    return LPInfo(wert, g, last, frei, (np.abs(frei) <= 1e-7).astype(float), I.flusskosten * last)


def szenario_merkmale(inst, s: int) -> tuple[np.ndarray, np.ndarray]:
    I = inst.roh
    d = I.d[s]
    D = max(float(d.sum()), 1e-12)
    start = (I.fuss[:, None] == I.ursprung) @ d
    ziel = (I.kopf[:, None] == I.ziel) @ d
    ersparnis = np.maximum(I.flusskosten.mean() - I.flusskosten, 0) * np.minimum(D, I.kapazitaet)
    return (np.column_stack([ersparnis, ersparnis - I.fixkosten, I.kapazitaet / D,
                            (start + ziel) / (2 * D), I.fixkosten]),
            np.array([D / max(float(I.d.sum(axis=1).max()), 1e-12), D / I.kapazitaet.sum()]))


def merkmale(inst, s: int, x: np.ndarray, theta: float, runde: int, lp: LPInfo,
             prev: np.ndarray | None, mit: np.ndarray | None, n_mit: int,
             szen: tuple[np.ndarray, np.ndarray] | None = None) -> np.ndarray:
    """X (m × 26) eines Zustands, Spalten wie `ridge_merkmale.SPALTEN`. prev / mit = None ohne echten Lagrange-Cut."""
    m = inst.m
    u = np.asarray(inst.roh.kapazitaet, float)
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
