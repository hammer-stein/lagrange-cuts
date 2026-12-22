"""Merkmale Kern A–D für SMRCSP (Paket C, 22.12.2026; Plan `today/plan-smrcsp-dx-rls-nlrb.md` §3.1), Gegenstück zu
`netz_sslp.ridge_merkmale` mit **denselben 26 Spalten in derselben Reihenfolge und Familie**, damit Netz (Bauform C),
Training und Online-Code unverändert bleiben. C (Anker, Schranken) und D (Verlauf) wörtlich wie SSLP; neu gefasst sind
nur A (Szenariodaten) und B (Rekurs-LP bei x̂). Vor dem Training festgelegt und eingefroren.

Eine Zeile je Variable der ersten Stufe i: x_jt (Job j startet in t) oder z_tk (Erweiterung in 1..T0, geht nicht in
den Rekurs ein). Z_i = Kapazitätszeilen (t', k) der zweiten Stufe, in denen x_i mit Koeffizient r_jk steht (Job j läuft
in t' > T0); für z leer. Erwartete Bietlast ℓ_s(t', k) = Σ_b a_b^s · r^B_bk · (Starts von b, die t' überdecken) /
(Zahl der Starts von b), also gleichverteilter Start der angenommenen Bietjobs.

Skalierung wie SSLP: sk = m / max(|θ̂_s|, 1); Kostengrößen gehen als slog(Wert · sk) ein, Anteile unskaliert.

| Spalte | SSLP | SMRCSP (je Variable i) |
|---|---|---|
| a_erl | Erlös Σ h q | Konfliktkosten Σ_{Z_i} b_k · r_jk · ℓ_s / R_k (Kosten, slog·sk); z: 0 |
| a_netto | Netto-Erlös | c_i + Konfliktkosten (Kosten, slog·sk) |
| a_bed | Bedarf/u | Σ_{Z_i} r_jk / R_k / K (Last von x_i in der zweiten Stufe relativ zur Kapazität); z: 0 |
| a_best | Anteil „beste Anlage“ | Rang von t im Fenster von j, (t − 1)/(|Fenster| − 1) ∈ [0, 1]; z: −1 (Typmarke) |
| a_kost | c_j | c_i: Fertigstellungszeit bzw. b_k (Kosten, slog·sk) |
| a_anw (global) | Anteil anwesender Kunden | Anteil angenommener Bietjobs Σ_b a_b^s / |J_B| |
| a_bed_mittel (global) | mittlerer Bedarf/u | Mittel von ℓ_s / R_k über alle Kapazitätszeilen |
| b_dual | Benders-Steigung | Benders-Steigung g_i (slog·sk) |
| b_last | Last/u | Mittel über Z_i der LP-Gesamtlast (Bietjobs + x̂) / R_k; z: 0 |
| b_ueber | Überlauf y0/u | Mittel über Z_i der LP-Erweiterung u_t'k; z: 0 |
| b_bind | Kapazität straff | Anteil straffer Kapazitätszeilen in Z_i; z: 0 |
| b_erl | Erlös Σ q y | Erweiterungskosten Σ_{Z_i} b_k · u_t'k im LP (slog·sk); z: 0 |
| b_dual_mittel, C, D | – | wie SSLP |
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from netz_sslp.ridge_merkmale import SPALTEN, skala, slog

NAMEN = [n for n, _, _ in SPALTEN]


@dataclass
class LPInfo:
    """Rekurs-LP des Szenarios bei x̂ (Felder wie `ridge_merkmale.LPInfo`)."""
    wert: float
    lam: np.ndarray          # Benders-Steigung g_i (Code-Vorzeichen wie der Kern)
    last: np.ndarray         # Mittel über Z_i: (Bietlast + x̂-Last) / R_k
    ueber: np.ndarray        # Mittel über Z_i: u_t'k
    bind: np.ndarray         # Anteil straffer Zeilen in Z_i
    erl: np.ndarray          # Σ_{Z_i} b_k u_t'k


def _zeilen_mittel(st: dict, werte: np.ndarray) -> np.ndarray:
    maske = st["C"] > 0
    n = maske.sum(1)
    return np.where(n > 0, (maske @ werte) / np.maximum(n, 1), 0.0)


def lp_bei(sz, x: np.ndarray) -> LPInfo:
    """Rekurs-LP von `sz` (`smrcsp.wirt.Szenario`) bei x lösen und auslesen; Variablen y, dann u (Zeilenfolge)."""
    ic = sz.inst
    st = ic.struktur
    x = np.asarray(x, float)
    wert, _, g = sz.benders(x)
    v = np.asarray(sz.lp.getAttr("X", sz.lp_var), float)
    u = v[len(v) - len(st["zeilen"]):]
    slack = np.asarray(sz.lp.getAttr("Slack", sz.lp_kap), float)
    M = ic.roh.M
    gesamt = st["R"] - slack + M * u          # Bietlast + x̂-Last je Zeile
    bind = (np.abs(slack) <= 1e-7).astype(float)
    return LPInfo(wert=float(wert), lam=np.asarray(g, float), last=_zeilen_mittel(st, gesamt / st["R"]),
                  ueber=_zeilen_mittel(st, u), bind=_zeilen_mittel(st, bind), erl=(st["C"] > 0) @ (st["b"] * u))


def bietlast(ic, s: int) -> np.ndarray:
    """ℓ_s(t', k) je Kapazitätszeile (Zeilenfolge von `ic.struktur`)."""
    I = ic.roh
    zeilen = ic.struktur["zeilen"]
    ell = np.zeros(len(zeilen))
    for r, (t, k) in enumerate(zeilen):
        for b in range(I.nB):
            if I.a[s][b]:
                ell[r] += I.rB[b][k] * len(I.SB(b, t)) / len(I.fensterB(b))
    return ell


def szenario_merkmale(ic, s: int) -> tuple[np.ndarray, np.ndarray]:
    """Familie A ohne Skalierung (Spalten a_erl, a_netto, a_bed, a_best, a_kost) und global (a_anw, a_bed_mittel)."""
    I, st = ic.roh, ic.struktur
    ell = bietlast(ic, s)
    konflikt = st["C"] @ (st["b"] * ell / st["R"])
    bed = (st["C"] @ (1.0 / st["R"])) / I.K
    rang = np.full(ic.m, -1.0)
    for i, (j, t) in enumerate(ic.xidx):
        f = I.fenster(j)
        rang[i] = (t - f[0]) / max(len(f) - 1, 1)
    je = np.column_stack([konflikt, ic.c + konflikt, bed, rang, ic.c])
    return je, np.array([float(np.mean(I.a[s])), float(np.mean(ell / st["R"]))])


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
