"""MILP-Orakel außerhalb des Solvers (P0.5 Schritt 4): Cut-Höhe bei gegebenem lambda für Maß A (P1.1) und das
Nachtraining (Ziele b, c).

Benutzt genau das Oracle des Solvers (`models.BinaryOracle`, `oracles.solve_oracle`, MIPGap wie im Kern), damit eine
Höhe hier dieselbe Zahl ist wie im Lauf. Höhe am Anker y: l = L_s(lambda) + lambda^T y mit L aus der dualen Schranke
(gültig, auch bei Abbruch). Gradient der Höhe nach lambda: y - z* (z* = Oracle-Lösung; bei Abbruch die beste
gefundene). Zeitlimit je MILP 60 s (P0.5 Konvention 11); Abbrüche werden gezählt.

Parallel über einen Prozess-Pool (spawn): je Prozess eine Gurobi-Umgebung und je Instanz ein Oracle-Modell.
`prozesse=0` rechnet im eigenen Prozess (Tests, kleine Mengen).
"""
from __future__ import annotations

from dataclasses import dataclass
from multiprocessing import get_context

import numpy as np

ZEITLIMIT = 60.0          # P0.5 Konvention 11

_W: dict = {}             # Zustand je Arbeitsprozess


def _start(instanzen: dict, zeitlimit: float) -> None:
    from .models import make_env
    from .results import Config

    cfg = Config()
    _W.clear()
    _W.update(cfg=cfg, env=make_env(cfg), instanzen=instanzen, oracles={}, zeitlimit=zeitlimit)


def _loese(aufgabe):
    from .models import BinaryOracle
    from .oracles import solve_oracle
    from .extensions import inner_mip_gap
    from .results import Counters

    name, s, lam, y = aufgabe
    if name not in _W["oracles"]:
        _W["oracles"][name] = BinaryOracle(_W["instanzen"][name], _W["env"], _W["cfg"])
    # Ohne Vorwissen aus früheren Solves des Prozesses lösen: sonst hinge z* bei Gleichständen davon ab, welche
    # Aufgaben ein Prozess vorher hatte, und das Training wäre nicht reproduzierbar (Höhe ist davon unberührt).
    _W["oracles"][name].model.reset(0)
    res = solve_oracle(_W["oracles"][name], int(s), np.asarray(lam, float), _W["zeitlimit"],
                       inner_mip_gap(_W["cfg"]), Counters())
    hoehe = res.value_at(np.asarray(y, float))
    return (np.nan if hoehe is None else hoehe, res.z, res.status, res.runtime)


@dataclass
class Ergebnis:
    hoehe: np.ndarray        # Cut-Höhe am Anker (NaN ohne Schranke)
    z: np.ndarray            # Oracle-Lösung je Aufgabe, auf das größte n mit 0 aufgefüllt
    geloest: np.ndarray      # Aufgabe hat eine geprüfte Lösung z*
    abgebrochen: np.ndarray  # Zeitlimit erreicht
    laufzeit: np.ndarray

    def gradient(self, y) -> np.ndarray:
        """d Höhe / d lambda = y - z* (aufgefüllt; Zeilen ohne Lösung und aufgefüllte Stellen: 0)."""
        g = _auffuellen(y, self.z.shape[1]) - self.z
        g[~self.geloest] = 0.0
        return g


def _auffuellen(reihen, breite: int) -> np.ndarray:
    out = np.zeros((len(reihen), breite))
    for k, r in enumerate(reihen):
        r = np.asarray(r, float)
        out[k, :len(r)] = r
    return out


class MilpOrakel:
    def __init__(self, instanzen: dict, prozesse: int = 0, zeitlimit: float = ZEITLIMIT):
        self.instanzen, self.prozesse, self.zeitlimit = dict(instanzen), int(prozesse), float(zeitlimit)
        self.abbrueche, self.loesungen = 0, 0
        self.pool = None
        if self.prozesse > 0:
            self.pool = get_context("spawn").Pool(self.prozesse, initializer=_start,
                                                  initargs=(self.instanzen, self.zeitlimit))
        else:
            _start(self.instanzen, self.zeitlimit)

    def hoehen(self, namen, szenarien, lams, ys) -> Ergebnis:
        """Höhe je Aufgabe (Instanzname, Szenario, lambda, Anker y)."""
        auf = [(n, s, np.asarray(l, float), np.asarray(y, float)) for n, s, l, y in zip(namen, szenarien, lams, ys)]
        if self.pool is not None:
            res = self.pool.map(_loese, auf, chunksize=max(1, len(auf) // (8 * self.prozesse)))
        else:
            res = [_loese(a) for a in auf]
        n = max((len(a[2]) for a in auf), default=0)
        z = np.zeros((len(auf), n))
        geloest = np.array([r[1] is not None for r in res], bool)
        for k, r in enumerate(res):
            if r[1] is not None:
                z[k, :len(r[1])] = r[1]
        abg = np.array([r[2] == "time_limit" for r in res], bool)
        self.abbrueche += int(abg.sum())
        self.loesungen += len(res)
        return Ergebnis(hoehe=np.array([r[0] for r in res], float), z=z, geloest=geloest, abgebrochen=abg,
                        laufzeit=np.array([r[3] for r in res], float))

    def schliessen(self) -> None:
        if self.pool is not None:
            self.pool.close()
            self.pool.join()
            self.pool = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.schliessen()
