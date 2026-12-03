"""Orakel für Schritt 4 der Szenarienmittel-Cuts: λ* statt λ̄ für die ausgewählten Szenarien (Protokoll, Abschnitt
„Schritt 4“).

Je Szenario s der λ̄-Auswahl sucht ein Pool-Prozess λ* am Zustand der λ̄-Phase (Anker x̂, θ̂_s, inneres Modell von s),
iterativ ab λ̄: `orakel_labels.iterlag_separation` mit `start = λ̄` (ganzer Raum wie C&L `IterativeLag`,
α = 10·‖c‖₁, δ = 0,001, Budget je Szenario, wie die Orakel-Labels). Die MILPs des Orakels laufen auf einem eigenen
Szenario-Modell im Pool-Prozess; ihre Lösungen gehen nicht ins innere Modell des Wirts (das Orakel liefert nur die
Steigung). Rückgabe je s: Steigung π (Cut-Konvention des Lbb-Wirts: θ_s ≥ L − πᵀx mit L = min πᵀx + y) oder None.
"""
from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

ALPHA_C, DELTA = 10.0, 0.001          # wie die Orakel-Labels (voll_ac10_d0.001)

_ENV, _INST = None, {}


def suche(inst, env, s: int, x: np.ndarray, th: float, hist: list, pibar: np.ndarray, budget: float) -> dict:
    """λ* für Szenario s am Anker (x, th) mit innerem Modell hist, Start bei λ̄ (`pibar`)."""
    from netz_sslp.orakel_labels import iterlag_separation
    from sslp_wirte.modell import Szenario
    alpha = ALPHA_C * float(np.abs(inst.c).sum())
    x = np.asarray(x, float)
    t0 = time.time()
    e = iterlag_separation(env, Szenario(inst, s, env), inst.m, hist, x, float(th), alpha, DELTA,
                           1e-6 / max(alpha, 1.0), lambda: max(budget - (time.time() - t0), 0.0),
                           start=np.asarray(pibar, float))
    pi, pi0 = np.asarray(e["pi"], float), float(e["pi0"])
    ok = e["L"] is not None and pi0 > 1e-12 and bool(np.all(np.isfinite(pi)))
    return dict(s=s, pi=(pi / pi0) if ok else None, h=((e["L"] - pi @ x) / pi0 - th) if ok else None,
                milps=len(e["protokoll"]), zeit=time.time() - t0, grund=e["grund"], cut=bool(e["cut"]))


def lambda_stern(name: str, s: int, x: np.ndarray, th: float, hist: list, pibar: np.ndarray, budget: float) -> dict:
    """`suche` im Pool-Prozess (Umgebung und Instanz je Prozess einmal)."""
    global _ENV
    from sslp_wirte.daten import laden
    from sslp_wirte.modell import umgebung
    if _ENV is None:
        _ENV = umgebung(1)
    if name not in _INST:
        _INST[name] = laden(name)
    return suche(_INST[name], _ENV, s, x, th, hist, pibar, budget)


def stoeren(pi: np.ndarray, sigma: float, theta_s: float, z: np.ndarray) -> np.ndarray:
    """slog(π'·sk) = slog(π·sk) + σ·z je Standort, sk = m / max(|θ̂_s|, 1), slog(v) = sign(v)·log(1 + |v|); wie
    `netz_sslp.orakel_online.stoeren` (slog ist ungerade, die Vorzeichenkonvention spielt keine Rolle)."""
    sk = len(pi) / max(abs(float(theta_s)), 1.0)
    u = np.sign(pi * sk) * np.log1p(np.abs(pi * sk)) + sigma * z
    return np.sign(u) * np.expm1(np.abs(u)) / sk


class Orakel:
    """Aufrufbar mit einer Liste von Aufgaben (s, x, θ̂_s, inneres Modell, λ̄); rechnet sie parallel im Pool und gibt
    {s: Ergebnis} zurück. Der Wirt hält währenddessen seine Uhr an.

    Mit `sigma` > 0 (Schritt 4b) liefert das Orakel λ* gestört (`stoeren`); z ~ N(0, 1) je (Instanz, Aufruf, s) fest
    gezogen, für alle σ dieselben z. `h` bleibt die Verletzung des ungestörten λ*."""

    def __init__(self, name: str, pool: int, budget: float, sigma: float = 0.0):
        self.name, self.budget, self.sigma = name, budget, sigma
        self.ex = ProcessPoolExecutor(pool)
        self.aufruf = 0

    def __call__(self, aufgaben: list) -> dict:
        self.aufruf += 1
        fs = [self.ex.submit(lambda_stern, self.name, s, x, th, hist, pibar, self.budget)
              for s, x, th, hist, pibar in aufgaben]
        aus = {r["s"]: r for r in (f.result() for f in fs)}
        if self.sigma > 0:
            import zlib
            for s, x, th, hist, pibar in aufgaben:
                r = aus[s]
                if r["pi"] is not None:
                    z = np.random.default_rng([zlib.crc32(self.name.encode()), self.aufruf, s]).standard_normal(
                        len(r["pi"]))
                    r["pi"] = stoeren(np.asarray(r["pi"], float), self.sigma, th, z)
        return aus

    def schliessen(self) -> None:
        self.ex.shutdown()
