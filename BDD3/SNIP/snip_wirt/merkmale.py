"""SNIP-Merkmale je Sensorkante mit der Eingabeform von Bauform C."""
from __future__ import annotations

import numpy as np

from netz_sslp.ridge_merkmale import LPInfo, SPALTEN, skala, slog

NAMEN = [n for n, _, _ in SPALTEN]


def lp_bei(sz, x):
    wert, _, g = sz.benders(x)
    rlp = sz.rlp
    a = np.asarray(sz.inst.AD)
    i, j = a[:, 0].astype(int), a[:, 1].astype(int)
    pi = np.asarray([v.X for v in rlp.y.values()])
    slack = np.asarray([row.Slack for row in rlp.sub.values()])
    return LPInfo(wert, g, pi[j], np.abs(slack), np.abs(slack) <= 1e-7, pi[i])


def szenario_merkmale(inst, s):
    a = np.asarray(inst.AD)
    i, j = a[:, 0].astype(int), a[:, 1].astype(int)
    psi = inst.psi[s]
    hebel = (a[:, 2] - a[:, 3]) * psi[j]
    return np.column_stack([hebel, a[:, 3] * psi[j], psi[j], psi[i], a[:, 2]]), np.array([
        inst.p[s], inst.R / inst.m
    ])


def merkmale(inst, s: int, x: np.ndarray, theta: float, runde: int, lp: LPInfo,
             prev: np.ndarray | None, mit: np.ndarray | None, n_mit: int,
             szen: tuple[np.ndarray, np.ndarray] | None = None) -> np.ndarray:
    """X (m × 26) eines Zustands, Spalten wie `ridge_merkmale.SPALTEN`. prev / mit = None ohne echten Lagrange-Cut."""
    m = inst.m
    x = np.asarray(x, float)
    sk = skala(m, theta)
    je_a, gl_a = szen if szen is not None else szenario_merkmale(inst, s)
    a = np.column_stack([slog(je_a[:, 0] * sk), slog(je_a[:, 1] * sk), je_a[:, 2], je_a[:, 3], slog(je_a[:, 4] * sk)])
    b_dual = slog(lp.lam * sk)
    b = np.column_stack([b_dual, lp.last, lp.ueber, lp.bind, slog(lp.erl * sk)])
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
