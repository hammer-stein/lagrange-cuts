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

import gurobipy as gp
import numpy as np

from mittel_cuts.orakel import ALPHA_C, DELTA, stoeren

_ENV, _INST = None, {}


def jenseits_kappe(pi_exakt: np.ndarray, m: int, th: float) -> bool:
    """λ* jenseits der u-Kappe: max|slog(λ*·sk)| > U_DECKEL (kein Netz kann es vorschlagen; `hoehe.entartet`)."""
    from netz_sslp.hoehe import U_DECKEL
    from netz_sslp.ridge_merkmale import skala, slog
    return float(np.abs(slog(np.asarray(pi_exakt, float) * skala(m, th))).max()) > U_DECKEL


def suche(inst, env, s: int, x, th: float, hist: list, start, budget: float, ersatz: bool = False) -> dict:
    """λ*-Suche mit der Normierung α des Problems. Ersatz (nur mit `ersatz`, 25.12.2026, FMCND-Potenzialprobe): Liegt x̂ außerhalb der
    konvexen Hülle der zulässigen ganzzahligen Punkte von s, ist das Lagrange-Dual unbeschränkt; bei großem α endet die
    Suche dann mit π0 → 0 (kein λ*) oder mit λ* bis 1e11 jenseits der u-Kappe. Dann sucht das Orakel im Restbudget
    noch einmal mit α = 1 (Normierung von RLS*, R2), ab der LP-Lösung; ist α schon ≤ 1 oder bleibt λ* jenseits der
    Kappe, gibt es keinen Vorschlag. Endliche λ* innerhalb der Kappe bleiben unverändert (SSLP fast immer). Ein
    Gurobi-Fehler in der Suche (WS08 r04.5/r07.7: NaN/Inf im Modell) zählt wie „kein λ*“ (Grund `fehler: …`) und
    führt (mit `ersatz`) ebenfalls zum Ersatz; der Auftrag stürzt nicht mehr ab. Ohne `ersatz` ist alles wie bisher
    (Lernpfade `nlrb_daten`, SSLP).
    Skalenfrei (mit `ersatz`, 29.12.2026, Orakel-Prüfung `BDD3/ORAKEL_PRUEFUNG/20261229-001612`): Beide Läufe rechnen mit
    ρ = κ·π0, κ = max(α, 1) des Hauptlaufs, und prüfen UB in Einheiten von h (`iterlag_separation`, `skala`). Gleiche
    Aufgabe, gleiche Normierung; ändert nur die Zahlendarstellung. Vorher war λ* auf CFL-S unbrauchbar (π0 ~10⁻⁷) und
    FMCND lief nur über den Ersatz. SMRCSP und SNIP (κ = 1) bleiben bis auf die h-Toleranz gleich."""
    from netz_sslp.orakel_labels import iterlag_separation
    from sslp_wirte.problem import szenario
    alpha = getattr(inst, "orakel_alpha", None)
    if alpha is None:
        alpha = ALPHA_C * float(np.abs(inst.c).sum())
    x, th = np.asarray(x, float), float(th)
    t0 = time.time()
    rest = lambda: max(budget - (time.time() - t0), 0.0)
    sz = szenario(inst, s, env)

    kappa = max(alpha, 1.0) if ersatz else None

    def lauf(al, st):
        try:
            e = iterlag_separation(env, sz, inst.m, hist, x, th, al, DELTA,
                                   1e-6 if ersatz else 1e-6 / max(al, 1.0), rest,
                                   start=None if st is None else np.asarray(st, float), skala=kappa)
        except gp.GurobiError as f:                # numerisch (FMCND, WS08: „double array is Nan or Inf“)
            return dict(protokoll=[], grund=f"fehler: {f}"[:200]), None, None
        pi, pi0 = np.asarray(e["pi"], float), float(e["pi0"])
        ok = e["L"] is not None and pi0 > 1e-12 and bool(np.all(np.isfinite(pi)))
        lam = pi / pi0 if ok else None
        if lam is not None and ersatz and jenseits_kappe(lam, inst.m, th):
            lam = None
        return e, lam, ((e["L"] - pi @ x) / pi0 - th) if lam is not None else None

    e, lam, h = lauf(alpha, start)
    milps, grund = len(e["protokoll"]), e["grund"]
    if ersatz and lam is None and alpha > 1.0 and rest() > 0:
        e, lam, h = lauf(1.0, None)
        milps, grund = milps + len(e["protokoll"]), "ersatz_" + e["grund"]
    return dict(s=s, pi_exakt=lam, h=h, milps=milps, zeit=time.time() - t0, grund=grund)


def _im_pool(name: str, s: int, x, th: float, hist: list, start, budget: float, ersatz: bool = False) -> dict:
    global _ENV
    from sslp_wirte.problem import laden     # C&L-Instanzen, gen<seed>_… (10.12.), CFL-S cap… (19.12.)
    from sslp_wirte.modell import umgebung
    if _ENV is None:
        _ENV = umgebung(1)
    if name not in _INST:
        _INST[name] = laden(name)
    try:
        return suche(_INST[name], _ENV, s, x, th, hist, start, budget, ersatz)
    except Exception as e:                       # GurobiError lässt sich nicht picklen: Text mit Rückverfolgung
        import traceback
        raise RuntimeError(f"Orakel {name} s={s}: {type(e).__name__}: {e}\n{traceback.format_exc()}") from None


class OrakelR:
    """Aufrufbar mit [(s, x̂, θ̂_s, inneres Modell, Start oder None)] → {s: dict(pi, pi_exakt, h, milps, zeit, grund)}.
    Die Aufgaben einer Liste laufen parallel im Pool."""

    def __init__(self, name: str, pool: int, budget: float, sigma: float = 0.0, cache: Path | None = None,
                 abbruch_nach: int = 0, ersatz: bool = False):
        self.name, self.budget, self.sigma, self.ersatz = name, budget, sigma, ersatz
        self.ex = ProcessPoolExecutor(pool)
        self.aufruf = 0
        self.cache_datei, self.abbruch_nach = cache, abbruch_nach
        self.cache_marke = "|skalenfrei" if ersatz else ""   # `wurzel_diagnose` setzt "" (alter Cache, gleicher Pfad)
        self.alt: dict = {}
        self.treffer = self.abweichungen = self.neu = 0
        self.vorschlaege = 0                       # gelieferte λ' (für `ergebnis.json` der Pakete)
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
        if summe is not None:                          # skalenfreie Suche (29.12.): alte Ersatz-Caches nicht verwenden
            summe += self.cache_marke
        c = self.alt.get(self.aufruf) if self.cache_an else None
        if c is not None and c["eingabe"] == summe:
            self.treffer += 1
            roh = {int(s): r for s, r in c["ergebnisse"].items()}
        else:
            if c is not None:                           # Pfad weicht ab: Cache ab hier nicht mehr verwenden
                self.abweichungen += 1
                self.cache_an = False
            fs = [self.ex.submit(_im_pool, self.name, s, x, th, hist, start, self.budget, self.ersatz)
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
            self.vorschlaege += r["pi"] is not None
        return aus

    def schliessen(self) -> None:
        self.ex.shutdown()
