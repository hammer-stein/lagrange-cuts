"""Orakel für Schritt 4 der Szenarienmittel-Cuts: λ* statt λ̄ für die ausgewählten Szenarien (Protokoll, Abschnitt
„Schritt 4“).

Je Szenario s der λ̄-Auswahl sucht ein Pool-Prozess λ* am Zustand der λ̄-Phase (Anker x̂, θ̂_s, inneres Modell von s),
iterativ ab λ̄: `orakel_labels.iterlag_separation` mit `start = λ̄` (ganzer Raum wie C&L `IterativeLag`,
α = 10·‖c‖₁, δ = 0,001, Budget je Szenario, wie die Orakel-Labels). Die MILPs des Orakels laufen auf einem eigenen
Szenario-Modell im Pool-Prozess; ihre Lösungen gehen nicht ins innere Modell des Wirts (das Orakel liefert nur die
Steigung). Rückgabe je s: Steigung π (Cut-Konvention des Lbb-Wirts: θ_s ≥ L − πᵀx mit L = min πᵀx + y) oder None.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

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
    gezogen, für alle σ dieselben z. `h` bleibt die Verletzung des ungestörten λ*.

    Wiederanlauf (README-Regel 04.12.2026) über `cache`: Jeder Aufruf schreibt seine ungestörten Ergebnisse sofort als
    eine Zeile nach `cache` (JSON-Zeilen, mit Prüfsumme der Eingaben). Nach einem Abbruch rechnet der Wirt von vorn
    (sein Pfad ist deterministisch) und das Orakel antwortet für jeden Aufruf aus dem Cache, solange die Eingaben
    übereinstimmen; so ist der Pfad nachweislich derselbe, und nur die Wirtszeit (≤ 1 h) geht verloren. Weicht eine
    Eingabe ab, wird ab dort neu gerechnet (`abweichungen`). `abbruch_nach` (nur Rauchtest): nach so vielen neu
    gerechneten Aufrufen hart abbrechen."""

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
                    except json.JSONDecodeError:      # letzte Zeile beim Abbruch unvollständig
                        continue
                    self.alt[d["aufruf"]] = d

    @staticmethod
    def pruefsumme(aufgaben: list) -> str:
        h = hashlib.sha256()
        for s, x, th, hist, pibar in aufgaben:
            h.update(np.asarray([s, th], float).tobytes())
            h.update(np.asarray(x, float).tobytes())
            h.update(np.asarray(pibar, float).tobytes())
            h.update(np.asarray(hist, float).tobytes())
        return h.hexdigest()

    def __call__(self, aufgaben: list) -> dict:
        self.aufruf += 1
        summe = self.pruefsumme(aufgaben) if self.cache_datei is not None else None
        c = self.alt.get(self.aufruf) if self.cache_an else None
        if c is not None and c["eingabe"] == summe:
            self.treffer += 1
            roh = {int(s): r for s, r in c["ergebnisse"].items()}
        else:
            if c is not None:                       # Pfad weicht ab: Cache ab hier nicht mehr verwenden
                self.abweichungen += 1
                self.cache_an = False
            fs = [self.ex.submit(lambda_stern, self.name, s, x, th, hist, pibar, self.budget)
                  for s, x, th, hist, pibar in aufgaben]
            roh = {}
            for f in fs:
                r = f.result()
                roh[r["s"]] = dict(r, pi=None if r["pi"] is None else [float(v) for v in r["pi"]])
            self.neu += 1
            if self.cache_datei is not None:
                with open(self.cache_datei, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(dict(aufruf=self.aufruf, eingabe=summe, ergebnisse=roh)) + "\n")
                    fh.flush()
                    os.fsync(fh.fileno())
            if self.abbruch_nach and self.neu >= self.abbruch_nach:
                raise SystemExit(f"Rauchtest: Abbruch nach {self.neu} neu gerechneten Orakelaufrufen")
        aus = {s: dict(r, pi=None if r["pi"] is None else np.asarray(r["pi"], float)) for s, r in roh.items()}
        if self.sigma > 0:
            import zlib
            for s, x, th, hist, pibar in aufgaben:
                r = aus[s]
                if r["pi"] is not None:
                    z = np.random.default_rng([zlib.crc32(self.name.encode()), self.aufruf, s]).standard_normal(
                        len(r["pi"]))
                    r["pi"] = stoeren(r["pi"], self.sigma, th, z)
        return aus

    def schliessen(self) -> None:
        self.ex.shutdown()
