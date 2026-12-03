"""Orakel für das Reihungsverfahren (`reihung/wirt.py`): λ* im ganzen Raum je Szenario, bei angehaltener Wirtsuhr.

Suche wie die Orakel-Labels und Schritt 4 (`netz_sslp.orakel_labels.iterlag_separation`, α = 10·‖c‖₁, δ = 0,001,
Budget je Suche). Unterschied zu `mittel_cuts.orakel.Orakel`: Es gibt kein λ̄. Die Suche startet am zuletzt für s
gerechneten exakten λ* (`start`), beim ersten Mal wie C&L `IterativeLag` an der LP-Lösung (`start = None`). Der Start
ändert nur die Rechenzeit des Orakels, nicht das Verfahren; die Suche endet wie immer erst beim δ-Test.

Störung wie Schritt 4b (`mittel_cuts.orakel.stoeren`, slog-Maß): z ~ N(0, 1) fest je (Instanz, Aufruf, s). Geliefert
werden das exakte λ* (`pi_exakt`, nur für den nächsten Start) und der gestörte Vorschlag (`pi`, für das Verfahren).
Konvention wie im Lbb-Wirt: Cut θ_s ≥ L − πᵀx.
"""
from __future__ import annotations

import time
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from mittel_cuts.orakel import ALPHA_C, DELTA, stoeren

_ENV, _INST = None, {}


def suche(inst, env, s: int, x, th: float, hist: list, start, budget: float) -> dict:
    from netz_sslp.orakel_labels import iterlag_separation
    from sslp_wirte.modell import Szenario
    alpha = ALPHA_C * float(np.abs(inst.c).sum())
    x = np.asarray(x, float)
    t0 = time.time()
    e = iterlag_separation(env, Szenario(inst, s, env), inst.m, hist, x, float(th), alpha, DELTA,
                           1e-6 / max(alpha, 1.0), lambda: max(budget - (time.time() - t0), 0.0),
                           start=None if start is None else np.asarray(start, float))
    pi, pi0 = np.asarray(e["pi"], float), float(e["pi0"])
    ok = e["L"] is not None and pi0 > 1e-12 and bool(np.all(np.isfinite(pi)))
    return dict(s=s, pi_exakt=(pi / pi0) if ok else None, h=((e["L"] - pi @ x) / pi0 - th) if ok else None,
                milps=len(e["protokoll"]), zeit=time.time() - t0, grund=e["grund"])


def _im_pool(name: str, s: int, x, th: float, hist: list, start, budget: float) -> dict:
    global _ENV
    from sslp_wirte.daten import laden
    from sslp_wirte.modell import umgebung
    if _ENV is None:
        _ENV = umgebung(1)
    if name not in _INST:
        _INST[name] = laden(name)
    return suche(_INST[name], _ENV, s, x, th, hist, start, budget)


class OrakelR:
    """Aufrufbar mit [(s, x̂, θ̂_s, inneres Modell, Start oder None)] → {s: dict(pi, pi_exakt, h, milps, zeit, grund)}.
    Die Aufgaben einer Liste laufen parallel im Pool."""

    def __init__(self, name: str, pool: int, budget: float, sigma: float = 0.0):
        self.name, self.budget, self.sigma = name, budget, sigma
        self.ex = ProcessPoolExecutor(pool)
        self.aufruf = 0

    def __call__(self, aufgaben: list) -> dict:
        self.aufruf += 1
        fs = [self.ex.submit(_im_pool, self.name, s, x, th, hist, start, self.budget)
              for s, x, th, hist, start in aufgaben]
        aus = {r["s"]: r for r in (f.result() for f in fs)}
        for s, x, th, hist, start in aufgaben:
            r = aus[s]
            r["pi"] = r["pi_exakt"]
            if self.sigma > 0 and r["pi_exakt"] is not None:
                z = np.random.default_rng([zlib.crc32(self.name.encode()), self.aufruf, s]).standard_normal(
                    len(r["pi_exakt"]))
                r["pi"] = stoeren(np.asarray(r["pi_exakt"], float), self.sigma, th, z)
        return aus

    def schliessen(self) -> None:
        self.ex.shutdown()
