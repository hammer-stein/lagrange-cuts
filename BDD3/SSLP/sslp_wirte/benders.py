"""Gemeinsamer Zustand und Benders-LP-Phase (Level-Methode wie C&L `addBenders(method='level')`).

Die Phase ist für beide Wirte gleich, damit LP-Schranke und Benders-Steigungen übereinstimmen. Nachgebaut
einschließlich zweier Eigenheiten des C&L-Codes ([K2] im README):
- Nach dem Master-LP wird θ aus dem LP übernommen, x bleibt der zuletzt bewertete Punkt; die Verletzungsprüfung
  der nächsten Runde vergleicht also θ des LP-Optimums mit Q_s^LP am projizierten Punkt.
- Ein Benders-Cut kommt nur hinzu, wenn er θ_s um mehr als tol·(|θ_s|+1) verletzt (tol = 1e-4).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import gurobipy as gp
import numpy as np

from .daten import Instanz
from .modell import Master, Szenario, umgebung


@dataclass
class Zustand:
    inst: Instanz
    env: gp.Env
    master: Master
    szen: list[Szenario]
    steigungen: list[list[np.ndarray]] = field(default_factory=list)   # Benders-Steigungen g je Szenario (cutlist)
    n_cuts: int = 0
    n_unter: int = 0                                                     # gelöste Lagrange-Unterprobleme
    aufbauzeit: float = 0.0
    f32: bool = False                                                    # Rechnung wie Original unter NumPy 2 ([K3])

    @classmethod
    def aufbauen(cls, inst: Instanz, threads: int = 1, f32: bool = False) -> "Zustand":
        if hasattr(inst, "zustand_bauen"):        # anderes Problem (`sslp_wirte.problem`, z. B. CFL-S)
            return inst.zustand_bauen(cls, threads=threads, f32=f32)
        t0 = time.time()
        env = umgebung(threads)
        z = cls(inst=inst, env=env, master=Master(inst, env),
                szen=[Szenario(inst, s, env, f32=f32) for s in range(inst.S)],
                steigungen=[[] for _ in range(inst.S)], f32=f32)
        z._startrunde()
        z.aufbauzeit = time.time() - t0
        return z

    def _startrunde(self) -> None:
        """Wie C&L `BuildPrimal`/`addBenders(init=True)`: x aus dem Master mit Ziel 0, je Szenario ein Cut."""
        md = self.master.md
        md.setObjective(gp.LinExpr())
        md.optimize()
        x, _ = self.master.werte()
        self.master.ziel_setzen()
        for s, sz in enumerate(self.szen):
            _, const, g = sz.benders(x)
            self.master.benders_cut(s, const, g)
            self.steigungen[s].append(g)
            self.n_cuts += 1
        self.master.loesen()

    def benders_level(self, tol: float = 1e-4, zeitlimit: float = 3600.0) -> dict:
        """Level-Methode bis UB − LB <= tol·(|LB|+1) oder bis der Versuchspunkt stillsteht.

        Im f32-Modus (nur zur Prüfung gegen den Originalcode auf diesem Rechner) UB und Niveau in float32: Unter
        NumPy >= 2 (NEP 50) rechnet der C&L-Code so, weil c und p float32 sind; unter NumPy 1, mit dem C&L
        gerechnet haben, in float64. Standard ist float64 ([K3] im README)."""
        t0 = time.time()
        inst, ms = self.inst, self.master
        ub_float32 = self.f32
        f = np.float32 if ub_float32 else float
        c, p = (inst.c.astype(np.float32), inst.p.astype(np.float32)) if ub_float32 else (inst.c, inst.p)
        _, x, theta = ms.loesen()
        ub, lb, it, weiter, x_alt, neu = float("inf"), -float("inf"), 0, True, None, 0
        while weiter and time.time() - t0 < zeitlimit:
            it += 1
            weiter = False
            wert_x = sum((c[j] * float(x[j]) for j in range(inst.m)), f(0)) if ub_float32 else float(c @ x)
            for s, sz in enumerate(self.szen):
                wert, const, g = sz.benders(x)
                if theta[s] < wert - tol * (abs(theta[s]) + 1):
                    ms.benders_cut(s, const, g)
                    self.steigungen[s].append(g)
                    self.n_cuts += 1
                    neu += 1
                wert_x = wert_x + p[s] * wert
            lb, _, theta = ms.loesen()
            ub = min(ub, wert_x)
            if ub > lb + tol * (abs(lb) + 1) and (it == 1 or np.abs(x - x_alt).sum() > 1e-5):
                weiter = True
                x_alt = x.copy()
                x = ms.projektion(x, lb + 0.3 * (ub - lb))
        return {"iterationen": it, "zeit": time.time() - t0, "lb": lb, "ub": ub, "neue_cuts": neu}
