"""Lokale Multiplikatorsuche nach BDD-Paper §4.1 (wie SNIP/CFL-S, Paperlesart „PROX pur“).

t = 0: SB-Start, Orakel bei λ̂.  t >= 1: PROX-QP max η - δ_t/2 ||λ - λ^(t-1)||²,
η <= c x̄^v + (y^k - z̄^v)^T λ für alle bisherigen Punkte v; δ_t = δ0/(t+1), δ0 = 1e-2.
Abbruch: ℓ_t hebt sich nicht um γ (0,1 %, „γ%“ mit γ = 1e-1) über ℓ_(t-1), κ = 10 Updates, Zeit, fehlender Punkt.
E1 (Prop. 3): fixierte Komponenten λ_a = λ̂_a im QP und z_a = 1 im Orakel.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .modell import Cut, OrakelErgebnis, bester, loese_orakel, parameter


def angehoben(alt: float, neu: float, gamma: float) -> bool:
    return neu - alt > 1e-9 + gamma * abs(alt)


class Prox:
    def __init__(self, env: gp.Env, anker: np.ndarray, fix: tuple, lam_hat: np.ndarray):
        self.anker = anker
        md = self.md = gp.Model("prox", env=env)
        parameter(md)
        md.Params.Method = 2
        self.lam = [md.addVar(lb=-GRB.INFINITY) for _ in anker]
        self.eta = md.addVar(lb=-GRB.INFINITY)
        for a in fix:
            md.addLConstr(self.lam[a], GRB.EQUAL, float(lam_hat[a]))

    def flaeche(self, cx: float, z: np.ndarray) -> None:
        self.md.addLConstr(self.eta - gp.LinExpr((self.anker - z).tolist(), self.lam), GRB.LESS_EQUAL, float(cx))

    def loese(self, zentrum: np.ndarray, rho: float, zeit: float):
        q = gp.QuadExpr()
        for a, v in enumerate(self.lam):
            q.add(v * v, rho / 2.0)
            q.add(v, -rho * float(zentrum[a]))
        q.add(self.eta, -1.0)
        self.md.setObjective(q, GRB.MINIMIZE)
        self.md.Params.TimeLimit = max(zeit, 0.0)
        self.md.optimize()
        if self.md.Status != GRB.OPTIMAL:
            return None
        return np.asarray(self.md.getAttr("X", self.lam), float), float(self.eta.X)

    def schliesse(self) -> None:
        self.md.dispose()


@dataclass
class Suchergebnis:
    best: Cut | None
    ende: str
    updates: int = 0
    orakel: list[OrakelErgebnis] = field(default_factory=list)


def lokale_suche(env, orakel, s: int, anker: np.ndarray, lam_hat: np.ndarray, klassisch: Cut | None, zeit_rest,
                 cfg, fix: tuple = ()) -> Suchergebnis:
    kand = [klassisch]
    out = Suchergebnis(best=None, ende="kappa")
    res = loese_orakel(orakel, s, lam_hat, zeit_rest(), cfg.mip_gap, fix)
    out.orakel.append(res)
    kand.append(res.cut("SB", anker))
    if res.L is None or not res.punkt_ok:
        out.ende = "start_ohne_bound_oder_punkt"
    else:
        prox = Prox(env, anker, fix, lam_hat)
        prox.flaeche(res.cx, res.z)
        alt_wert, alt_lam = res.wert_am(anker), lam_hat
        for t in range(1, cfg.kappa + 1):
            if zeit_rest() <= 0:
                out.ende = "zeit"
                break
            qp = prox.loese(alt_lam, cfg.delta0 / (t + 1), zeit_rest())
            if qp is None:
                out.ende = "prox_nicht_optimal"
                break
            lam_t = qp[0]
            res = loese_orakel(orakel, s, lam_t, zeit_rest(), cfg.mip_gap, fix)
            out.orakel.append(res)
            out.updates = t
            kand.append(res.cut("LAGRANGE", anker))
            if res.L is None or not res.punkt_ok:
                out.ende = "ohne_bound_oder_punkt"
                break
            prox.flaeche(res.cx, res.z)
            wert = res.wert_am(anker)
            if not angehoben(alt_wert, wert, cfg.gamma):
                out.ende = "keine_anhebung"
                break
            alt_wert, alt_lam = wert, lam_t
        prox.schliesse()
    out.best = bester(kand)
    return out
