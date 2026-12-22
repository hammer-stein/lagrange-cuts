"""Orakel für das Reihungsverfahren (`reihung/wirt.py`): λ* im ganzen Raum je Szenario, bei angehaltener Wirtsuhr.

Suche wie die Orakel-Labels und Schritt 4 (`netz_sslp.orakel_labels.iterlag_separation`, α = 10·‖c‖₁, δ = 0,001,
Budget je Suche). Unterschied zu `mittel_cuts.orakel.Orakel`: Es gibt kein λ̄. Die Suche startet am zuletzt für s
gerechneten exakten λ* (`start`), beim ersten Mal wie C&L `IterativeLag` an der LP-Lösung (`start = None`). Der Start
ändert nur die Rechenzeit des Orakels, nicht das Verfahren; die Suche endet wie immer erst beim δ-Test.

Störung wie Schritt 4b (`mittel_cuts.orakel.stoeren`, slog-Maß): z ~ N(0, 1) fest je (Instanz, Aufruf, s). Geliefert
werden das exakte λ* (`pi_exakt`, nur für den nächsten Start) und der gestörte Vorschlag (`pi`, für das Verfahren).
Konvention wie im Lbb-Wirt: Cut θ_s ≥ L − πᵀx.

Wiederanlauf (README-Regel 04.12.2026, wie `mittel_cuts.orakel.Orakel`): Mit `cache` schreibt jeder Aufruf seine
ungestörten Ergebnisse sofort als eine Zeile nach `cache` (JSON-Zeilen, mit Prüfsumme der Eingaben: Szenario, Anker,
θ̂_s, inneres Modell, Start). Nach einem Abbruch rechnet der Wirt von vorn (sein Pfad ist deterministisch), und das
Orakel antwortet aus dem Cache, solange die Prüfsumme stimmt. Jeder Treffer weist nach, dass der Pfad derselbe ist;
verloren geht nur die Wirtszeit. Weicht eine Eingabe ab, wird ab dort neu gerechnet (`abweichungen`). Die Störung
wird aus dem ungestörten λ* neu gezogen (z fest je Instanz, Aufruf, Szenario), ist also ebenfalls dieselbe.
`abbruch_nach` (nur Rauchtest): nach so vielen neu gerechneten Aufrufen hart abbrechen.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from mittel_cuts.orakel import ALPHA_C, DELTA, stoeren

_ENV, _INST = None, {}


def suche(inst, env, s: int, x, th: float, hist: list, start, budget: float) -> dict:
    from netz_sslp.orakel_labels import iterlag_separation
    from sslp_wirte.problem import szenario
    alpha = getattr(inst, "orakel_alpha", None)
    if alpha is None:
        alpha = ALPHA_C * float(np.abs(inst.c).sum())
    x = np.asarray(x, float)
    t0 = time.time()
    e = iterlag_separation(env, szenario(inst, s, env), inst.m, hist, x, float(th), alpha, DELTA,
                           1e-6 / max(alpha, 1.0), lambda: max(budget - (time.time() - t0), 0.0),
                           start=None if start is None else np.asarray(start, float))
    pi, pi0 = np.asarray(e["pi"], float), float(e["pi0"])
    ok = e["L"] is not None and pi0 > 1e-12 and bool(np.all(np.isfinite(pi)))
    return dict(s=s, pi_exakt=(pi / pi0) if ok else None, h=((e["L"] - pi @ x) / pi0 - th) if ok else None,
                milps=len(e["protokoll"]), zeit=time.time() - t0, grund=e["grund"])


def _im_pool(name: str, s: int, x, th: float, hist: list, start, budget: float) -> dict:
    global _ENV
    from sslp_wirte.problem import laden     # C&L-Instanzen, gen<seed>_… (10.12.), CFL-S cap… (19.12.)
    from sslp_wirte.modell import umgebung
    if _ENV is None:
        _ENV = umgebung(1)
    if name not in _INST:
        _INST[name] = laden(name)
    return suche(_INST[name], _ENV, s, x, th, hist, start, budget)


class OrakelR:
    """Aufrufbar mit [(s, x̂, θ̂_s, inneres Modell, Start oder None)] → {s: dict(pi, pi_exakt, h, milps, zeit, grund)}.
    Die Aufgaben einer Liste laufen parallel im Pool."""

    def __init__(self, name: str, pool: int, budget: float, sigma: float = 0.0, cache: Path | None = None,
                 abbruch_nach: int = 0):
        self.name, self.budget, self.sigma = name, budget, sigma
        self.ex = ProcessPoolExecutor(pool)
        self.aufruf = 0
        self.cache_datei, self.abbruch_nach = cache, abbruch_nach
        self.alt: dict = {}
        self.treffer = self.abweichungen = self.neu = 0
        self.cache_an = True
        if cache is not None and cache.exists():
            for zeile in cache.read_text(encoding="utf-8").splitlines():
                if zeile.strip():
                    try:
                        d = json.loads(zeile)
                    except json.JSONDecodeError:          # letzte Zeile beim Abbruch unvollständig
                        continue
                    self.alt[d["aufruf"]] = d

    @staticmethod
    def pruefsumme(aufgaben: list) -> str:
        h = hashlib.sha256()
        for s, x, th, hist, start in aufgaben:
            h.update(np.asarray([s, th], float).tobytes())
            h.update(np.asarray(x, float).tobytes())
            h.update(np.asarray(hist, float).tobytes())
            h.update(b"-" if start is None else np.asarray(start, float).tobytes())
        return h.hexdigest()

    def __call__(self, aufgaben: list) -> dict:
        self.aufruf += 1
        summe = self.pruefsumme(aufgaben) if self.cache_datei is not None else None
        c = self.alt.get(self.aufruf) if self.cache_an else None
        if c is not None and c["eingabe"] == summe:
            self.treffer += 1
            roh = {int(s): r for s, r in c["ergebnisse"].items()}
        else:
            if c is not None:                           # Pfad weicht ab: Cache ab hier nicht mehr verwenden
                self.abweichungen += 1
                self.cache_an = False
            fs = [self.ex.submit(_im_pool, self.name, s, x, th, hist, start, self.budget)
                  for s, x, th, hist, start in aufgaben]
            roh = {}
            for f in fs:
                r = f.result()
                roh[r["s"]] = dict(r, pi_exakt=None if r["pi_exakt"] is None else [float(v) for v in r["pi_exakt"]])
            self.neu += 1
            if self.cache_datei is not None:
                with open(self.cache_datei, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(dict(aufruf=self.aufruf, eingabe=summe, ergebnisse=roh)) + "\n")
                    fh.flush()
                    os.fsync(fh.fileno())
            if self.abbruch_nach and self.neu >= self.abbruch_nach:
                raise SystemExit(f"Rauchtest: Abbruch nach {self.neu} neu gerechneten Orakelaufrufen")
        aus = {s: dict(r, pi_exakt=None if r["pi_exakt"] is None else np.asarray(r["pi_exakt"], float))
               for s, r in roh.items()}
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
