"""Genau eine lokale Multiplikatorsuche nach Paper §4.1 (S5; B5.1–B5.5).

Für ein Szenario s und einen festen Anker y^k:
    t = 0:   SB-Start, Oracle bei lambda^0 = aktuelles LP-lambda
    t >= 1:  PROX-QP  max eta - delta_t/2 ||lambda - lambda^(t-1)||^2
             s.t. eta <= c^T x^v + (y^k - z^v)^T lambda  (alle bisherigen Flächen v)
             -> lambda^t, danach Oracle bei lambda^t
Abbruch: keine ausreichende Anhebung von l_t = L_t + lambda_t^T y^k gegenüber
l_(t-1), kappa Updates, fehlender Bound/Punkt, QP-Fehler oder Zeitende.
Zurückgegeben wird der beste *zertifizierte* Cut am Anker (klassischer Cut als
Rückfall eingeschlossen). PROX-Flächen sind obere Schranken an D_s, keine
Benders-Cuts, und werden nach dem Suchlauf verworfen.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .cuts import Cut, best_at_anchor
from .models import apply_common_params, get_values
from .oracles import LPResult, OracleResult, Workspace, solve_oracle, status_name
from .results import inner_improved


# ---------------------------------------------------------------------------
# PROX als lokales konvexes QP (B5.5): lambda, eta vorzeichenfrei.
# ---------------------------------------------------------------------------
class ProxModel:
    def __init__(self, ws: Workspace, anchor: np.ndarray, fixed: tuple, lam_hat: np.ndarray,
                 basis: np.ndarray | None = None):
        n = ws.inst.n
        self.anchor = anchor
        md = self.model = gp.Model("prox", env=ws.env)
        apply_common_params(md, ws.cfg)
        md.Params.Method = 2
        self.lam = [md.addVar(lb=-GRB.INFINITY, name=f"lam[{i}]") for i in range(n)]
        self.eta = md.addVar(lb=-GRB.INFINITY, name="eta")
        # E1: einzige zusätzliche Lambda-Beschränkungen sind die Fixierungsgleichungen
        for i in fixed:
            md.addLConstr(self.lam[i], GRB.EQUAL, float(lam_hat[i]), name=f"fix[{i}]")
        # P1.3 (Spann, angelehnt an Chen & Luedtke 2022): lambda = B beta mit den Spalten von basis (n x K)
        if basis is not None:
            beta = [md.addVar(lb=-GRB.INFINITY, name=f"beta[{k}]") for k in range(basis.shape[1])]
            for i in range(n):
                md.addLConstr(self.lam[i] - gp.LinExpr(basis[i].tolist(), beta), GRB.EQUAL, 0.0, name=f"spann[{i}]")
        self.surfaces = 0
        self.last: dict | None = None    # [K18] P5: Modellwert eta, Flächen, Status, Aufwand des letzten QP

    def add_surface(self, cx: float, z: np.ndarray) -> None:
        """eta - (y^k - z)^T lambda <= c^T x  (obere affine Schranke an D_s)."""
        g = (self.anchor - z).tolist()
        self.model.addLConstr(self.eta - gp.LinExpr(g, self.lam), GRB.LESS_EQUAL, float(cx))
        self.surfaces += 1

    def solve(self, center: np.ndarray, delta: float, time_limit: float) -> np.ndarray | None:
        """min delta/2 ||lambda - center||^2 - eta; nur verlässlich optimale Lösung zählt."""
        assert self.surfaces >= 1
        quad = gp.QuadExpr()
        for i, var in enumerate(self.lam):
            quad.add(var * var, delta / 2.0)
            quad.add(var, -delta * float(center[i]))
        quad.add(self.eta, -1.0)
        self.model.setObjective(quad, GRB.MINIMIZE)
        self.model.Params.TimeLimit = max(time_limit, 0.0)
        self.model.optimize()
        md = self.model
        self.last = {"status": status_name(md.Status), "surfaces": self.surfaces, "runtime": md.Runtime,
                     "work": md.Work, "eta": self.eta.X if md.Status == GRB.OPTIMAL else None}
        if self.model.Status != GRB.OPTIMAL:
            return None
        return get_values(self.model, "X", self.lam)

    def dispose(self) -> None:
        self.model.dispose()


# ---------------------------------------------------------------------------
# Ergebnis eines Suchlaufs.
# ---------------------------------------------------------------------------
@dataclass
class SearchOutcome:
    best: Cut | None
    stop_reason: str
    updates: int = 0
    lift_over_classic: float = 0.0
    oracle_results: list[OracleResult] = field(default_factory=list)  # neu ausgeführte Solves
    prox_failure: dict | None = None      # [K18] letzter QP, falls er nicht optimal endete
    kandidaten: list = field(default_factory=list)   # alle zertifizierten Kandidaten (P1.5 alle_cuts)


def _cuts_von(ws: Workspace, s: int) -> list:
    """Mastercuts des Szenarios s (ohne Zulässigkeits-Cuts), inkrementell nach Szenario indiziert."""
    alle = ws.cuts() if ws.cuts is not None else []
    idx = ws.cut_index
    if idx.get("n", 0) > len(alle):          # Liste neu aufgebaut (z. B. nach Checkpoint): neu indizieren
        idx.clear()
    nach_s = idx.setdefault("nach_s", {})
    for c in alle[idx.get("n", 0):]:
        if not c.is_feasibility:
            nach_s.setdefault(c.scenario, []).append(c)
    idx["n"] = len(alle)
    return nach_s.get(s, [])


def _gedaechtnis_start(ws: Workspace, s: int, anchor: np.ndarray):
    """P1.2: Steigung des am Anker höchsten bisherigen Cuts (bei Gleichstand der früher erzeugte)."""
    kand = list(_cuts_von(ws, s))
    if s in ws.vorige_cut:
        kand.append(ws.vorige_cut[s])
    best = best_at_anchor([Cut(c.scenario, c.kind, c.intercept, c.slope, anchor) for c in kand])
    return None if best is None else np.asarray(best.slope, float).copy()


def _spann_basis(ws: Workspace, s: int, lam_hat: np.ndarray) -> np.ndarray:
    """P1.3: lambda_hat und die spann-1 jüngsten klassischen Cuts (LP) des Szenarios als Spalten."""
    lp = [c.slope for c in reversed(_cuts_von(ws, s)) if c.kind == "LP"][: max(ws.cfg.spann - 1, 0)]
    return np.column_stack([np.asarray(lam_hat, float)] + [np.asarray(v, float) for v in lp])


def _log_step(ws: Workspace, anchor_id: str, t: int, res: OracleResult, anchor, delta, kind, prox=None):
    ws.log.event("inner", anchor_id=anchor_id, kind=kind, t=t, delta=delta, lam=res.lam,
                 shifted_value=res.value_at(anchor), prox=prox, **res.record())
    if ws.erfassung is not None:
        ws.erfassung.oracle(res, t, kind, delta, prox, res.value_at(anchor))


def sb_cut(ws: Workspace, s: int, anchor: np.ndarray, anchor_id: str, lp: LPResult) -> OracleResult:
    """Phase 2 (B4.3): einmal das binäre Oracle beim aktuellen LP-lambda."""
    res = solve_oracle(ws.oracle, s, lp.slope, ws.time_left(), ws.mip_gap, ws.counters)
    _log_step(ws, anchor_id, 0, res, anchor, None, "SB")
    return res


def _netz_pur(ws: Workspace, s: int, anchor: np.ndarray, anchor_id: str, lp: LPResult,
              classic: Cut | None, fixed: tuple) -> SearchOutcome:
    """Experiment Netz pur: ein MILP bei lambda_NN, Cut direkt übernommen. Input SB:R aus dem letzten
    Oracle-Punkt des Szenarios; fehlt er, einmal der SB-Solve bei lambda_hat wie im Training."""
    candidates = [classic] if classic is not None else []
    out = SearchOutcome(best=None, stop_reason="netz_pur")
    z = ws.netz.z_letzt.get(s)
    if z is None:
        res = solve_oracle(ws.oracle, s, lp.slope, ws.time_left(), ws.mip_gap, ws.counters, fixed)
        out.oracle_results.append(res)
        _log_step(ws, anchor_id, 0, res, anchor, None, "SB")
        cut = res.cut("SB", anchor, ws.model_hash)
        if cut is not None:
            candidates.append(cut)
        z = res.z if res.point_ok else None
    if z is not None and ws.time_left() > 0:
        lam_nn = ws.netz.start(s, anchor, lp, z)
        lam_nn[list(fixed)] = lp.slope[list(fixed)]
        res = solve_oracle(ws.oracle, s, lam_nn, ws.time_left(), ws.mip_gap, ws.counters, fixed)
        out.oracle_results.append(res)
        _log_step(ws, anchor_id, len(out.oracle_results) - 1, res, anchor, None, "NETZ")
        cut = res.cut("LAGRANGE", anchor, ws.model_hash)
        if cut is not None:
            candidates.append(cut)
        if res.point_ok:
            ws.netz.z_letzt[s] = np.asarray(res.z, float)
    out.best = best_at_anchor(candidates)
    out.kandidaten = candidates
    if out.best is not None and classic is not None:
        out.lift_over_classic = out.best.value_at_anchor() - classic.value_at_anchor()
    return out


def _startpunkt(ws: Workspace, s: int, anchor: np.ndarray, lp: LPResult, z_sb, anchor_id: str = ""):
    """Experiment: erster Schritt nach dem SB-Solve (Netz, Subgradientenschritt, vorige Steigung, Gedächtnis,
    Szenario-Mittel) und seine Art; (None, None) = PROX ab lambda_hat wie im Kern."""
    cfg = ws.cfg
    if ws.komitee is not None:                       # P0.5 Schritt 7: Netz-Komitee, lambda_ref nach dem Wirt
        return ws.komitee.start(ws, s, anchor, anchor_id, lp, z_sb), "NETZ"
    if ws.netz is not None:
        return ws.netz.start(s, anchor, lp, z_sb, ws.vorige.get(s)), "NETZ"
    if cfg.start == "subgradient" and lp.primal_value and lp.primal_value > 0:
        m = (anchor > 0) & (anchor < 1)
        schritt = lp.primal_value / ws.inst.n * cfg.start_c * (anchor - np.asarray(z_sb, float))
        return lp.slope + np.where(m, schritt, 0.0), "START"
    if cfg.start == "vorige" and s in ws.vorige:
        return ws.vorige[s].copy(), "START"
    if cfg.start == "gedaechtnis":
        lam = _gedaechtnis_start(ws, s, anchor)
        return (lam, "START") if lam is not None else (None, None)
    if cfg.start == "mittel":
        am = ws.anker_mittel
        if am.get("anchor_id") == anchor_id and am.get("n", 0) > 0:
            return am["summe"] / am["n"], "START"
    return None, None


def _start_nachfuehren(ws: Workspace, s: int, anchor_id: str, best: Cut | None) -> None:
    """Zustand der Startregeln nach der Suche fortschreiben (vorige, Gedächtnis, Szenario-Mittel)."""
    cfg = ws.cfg
    if best is None:
        return
    if cfg.start == "vorige" or (ws.netz is not None and ws.netz.bezug):
        ws.vorige[s] = np.asarray(best.slope, float).copy()
    if cfg.start == "gedaechtnis":
        ws.vorige_cut[s] = best
    if cfg.start == "mittel":
        am = ws.anker_mittel
        if am.get("anchor_id") != anchor_id:
            am.clear()
            am.update(anchor_id=anchor_id, summe=np.zeros(ws.inst.n), n=0)
        am["summe"] = am["summe"] + np.asarray(best.slope, float)
        am["n"] += 1


def local_search(ws: Workspace, s: int, anchor: np.ndarray, anchor_id: str, lp: LPResult,
                 classic: Cut | None, fixed: tuple = ()) -> SearchOutcome:
    """Phase 3 (B4.4, B5.3): SB-Start und höchstens kappa PROX-Updates."""
    cfg = ws.cfg
    if ws.netz is not None and cfg.netz_pur:
        return _netz_pur(ws, s, anchor, anchor_id, lp, classic, fixed)
    lam_hat = lp.slope
    candidates = [classic] if classic is not None else []
    out = SearchOutcome(best=None, stop_reason="")

    # t = 0: SB-Start bei lambda^0 = lambda_hat (mit E1-Fixierungen, falls aktiv)
    res = solve_oracle(ws.oracle, s, lam_hat, ws.time_left(), ws.mip_gap, ws.counters, fixed)
    out.oracle_results.append(res)
    _log_step(ws, anchor_id, 0, res, anchor, None, "SB")
    cut = res.cut("SB", anchor, ws.model_hash)
    if cut is not None:
        candidates.append(cut)

    prox = None
    if res.bound is None or not res.point_ok:
        out.stop_reason = "start_without_bound_or_point"
    else:
        basis = _spann_basis(ws, s, lam_hat) if cfg.spann else None
        prox = ProxModel(ws, anchor, fixed, lam_hat, basis)
        prox.add_surface(res.cx, res.z)
        prev_value, prev_lam = res.value_at(anchor), lam_hat
        out.stop_reason = "kappa"
        t_start = 1
        if ws.verlauf is not None and ws.verlauf.mitschnitt is not None:     # P0.5: Merkmalszustand mitschneiden
            from .merkmale import zustand_online
            ws.verlauf.mitschnitt.append((anchor_id, s, zustand_online(ws, s, anchor, anchor_id, lp, res.z)))
        lam_nn, art = _startpunkt(ws, s, anchor, lp, res.z, anchor_id)
        if lam_nn is not None and cfg.kappa >= 1:
            # Experiment Netz-Start bzw. Startregel: lambda^1 (Input SB:R aus dem Solve t = 0), zählt als
            # erstes Update; ohne Anhebungsprüfung, PROX zentriert danach bei lambda^1.
            lam_nn[list(fixed)] = lam_hat[list(fixed)]
            res = solve_oracle(ws.oracle, s, lam_nn, ws.time_left(), ws.mip_gap, ws.counters, fixed)
            out.oracle_results.append(res)
            out.updates = t_start = 1
            _log_step(ws, anchor_id, 1, res, anchor, None, art)
            cut = res.cut("LAGRANGE", anchor, ws.model_hash)
            if cut is not None:
                candidates.append(cut)
            if res.point_ok:
                prox.add_surface(res.cx, res.z)
            if res.bound is None or not res.point_ok:
                out.stop_reason, t_start = "no_bound_or_point", cfg.kappa + 1
            else:
                prev_value, prev_lam, t_start = res.value_at(anchor), lam_nn, 2
        for t in range(t_start, cfg.kappa + 1):
            if ws.time_left() <= 0:
                out.stop_reason = "time_limit"
                break
            delta = cfg.delta0 / (t + 1)
            lam_t = prox.solve(prev_lam, delta, ws.time_left())
            ws.counters.prox_solves += 1
            if lam_t is None:
                out.stop_reason, out.prox_failure = "prox_not_optimal", prox.last
                break
            res = solve_oracle(ws.oracle, s, lam_t, ws.time_left(), ws.mip_gap, ws.counters, fixed)
            out.oracle_results.append(res)
            out.updates = t
            _log_step(ws, anchor_id, t, res, anchor, delta, "LAGRANGE", prox.last)
            cut = res.cut("LAGRANGE", anchor, ws.model_hash)
            if cut is not None:
                candidates.append(cut)
            if res.point_ok:
                prox.add_surface(res.cx, res.z)
            if res.bound is None or not res.point_ok:
                out.stop_reason = "no_bound_or_point"
                break
            value = res.value_at(anchor)
            if not inner_improved(prev_value, value, cfg.gamma):
                out.stop_reason = "insufficient_lift"
                break
            prev_value, prev_lam = value, lam_t
        prox.dispose()

    out.best = best_at_anchor(candidates)
    out.kandidaten = candidates
    _start_nachfuehren(ws, s, anchor_id, out.best)
    if out.best is not None and classic is not None:
        out.lift_over_classic = out.best.value_at_anchor() - classic.value_at_anchor()
    return out
