"""Komitee im Solver (P0.5 Schritt 7; Grundansatz 7): drei Netze (netz_numpy-Dateien), eingesetzt wird das Mittel der
vorhergesagten lambda als erster Schritt der Suche nach dem SB-Solve (wo Startregel bzw. Netz lambda^1 setzen).

Merkmale aus merkmale.py (derselbe Zustand wie im Datensatz, Gleichheit in Schritt 2 geprüft), Spalten nach den
Gruppen in den Netzdateien. lambda_ref nach dem Wirt (merkmale.lam_ref_fuer). Die Rechenzeit der Vorhersagen läuft in
der gemessenen Laufzeit mit (Konvention 9) und wird zusätzlich gezählt.
Nur für volle Läufe: Fortgesetzten Läufen fehlt die Historie vor dem Checkpoint (merkmale.py).
"""
from __future__ import annotations

import time

import numpy as np

from .merkmale import eingaben, kopplung_fuer, spalten, zustand_online
from .netz_numpy import NetzNumpy


class Komitee:
    def __init__(self, pfade, inst):
        self.netze = [NetzNumpy(p) for p in pfade]
        m0 = self.netze[0].meta
        for nz in self.netze:
            if (nz.meta["spalten_token"], nz.meta["spalten_global"]) != (m0["spalten_token"], m0["spalten_global"]):
                raise ValueError(f"{nz.pfad}: andere Spalten als {self.netze[0].pfad}")
        ts, gs = spalten()
        if not set(m0["spalten_token"]) <= set(ts) or not set(m0["spalten_global"]) <= set(gs):
            raise ValueError("Spalten der Netzdateien passen nicht zum Merkmalsrezept dieser Version")
        self.ti = np.array([ts.index(c) for c in m0["spalten_token"]], int)
        self.gi = np.array([gs.index(c) for c in m0["spalten_global"]], int)
        self.spalten = list(m0["spalten_token"]) + list(m0["spalten_global"])
        self.inst, self.kp = inst, kopplung_fuer(inst)
        self.aufrufe, self.sekunden = 0, 0.0

    def eingaben(self, z):
        tok, glob = eingaben(self.inst, z, self.kp)
        return tok[:, self.ti], glob[self.gi]

    def lam(self, z) -> np.ndarray:
        xs, xg = self.eingaben(z)
        return np.mean([nz.steigung(z.lam_ref, z.q_lp, xs, xg, z.y) for nz in self.netze], axis=0)

    def start(self, ws, s: int, anchor, anchor_id: str, lp, z_sb) -> np.ndarray:
        t0 = time.perf_counter()
        lam = self.lam(zustand_online(ws, s, anchor, anchor_id, lp, z_sb))
        self.aufrufe += 1
        self.sekunden += time.perf_counter() - t0
        return lam

    def bericht(self) -> dict:
        return {"pfade": [str(nz.pfad) for nz in self.netze], "sha256": [nz.sha256 for nz in self.netze],
                "spalten": self.spalten, "vorhersagen": self.aufrufe, "sekunden": self.sekunden}
