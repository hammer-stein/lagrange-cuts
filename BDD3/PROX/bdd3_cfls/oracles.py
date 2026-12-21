"""Solves mit geprüften Resultaten und Zertifikaten (S3, S6; B3.7, B6.1, B6.6, B4.9).

Resultate sind Daten, keine lebenden Gurobi-Objekte. Jedes Resultat trennt
strikt zwischen
  * LP:   primalem Optimalwert und dual rekonstruiertem Cut-Achsenabschnitt,
  * MILP: unterem Bound L (ObjBoundC) und optionalem Incumbent U mit Punkt,
  * Master: primalem Wert und dual rekonstruierter unterer Schranke.
Ein Cut entsteht ausschließlich aus einem zertifizierten Wert (L bzw. a).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .cuts import Cut
from .data import Instance
from .models import BinaryOracle, CopyLP, FeasLP, Master, get_values
from .results import Counters, RunAbort, Status, eps_val

_STATUS = {GRB.OPTIMAL: "optimal", GRB.INFEASIBLE: "infeasible", GRB.INF_OR_UNBD: "inf_or_unbd",
           GRB.UNBOUNDED: "unbounded", GRB.TIME_LIMIT: "time_limit", GRB.INTERRUPTED: "interrupted",
           GRB.MEM_LIMIT: "memory_limit", GRB.SUBOPTIMAL: "suboptimal", GRB.NUMERIC: "numeric"}
_BOUND_STATUSES = (GRB.OPTIMAL, GRB.TIME_LIMIT, GRB.INTERRUPTED, GRB.MEM_LIMIT, GRB.SUBOPTIMAL)
GRB_INFINITY_LIKE = 1e100


@dataclass
class Workspace:
    """Arbeitsumgebung der Szenario-Solves eines Laufs: genau ein Kopie-LP,
    FEAS-LP und binäres Oracle (B2.4) plus Zähler, Protokoll und Zeitbudget."""
    inst: Instance
    cfg: object
    env: gp.Env
    lp: CopyLP
    feas: FeasLP
    oracle: BinaryOracle
    counters: Counters
    log: object
    model_hash: str
    time_left: object          # Callable[[], float]: aktuell einschlägiges Restbudget
    mip_gap: float = 0.0       # innerer MIPGap (E3: 0,005, sonst 0)
    erfassung: object = None   # [K18] Datenerfassung je Anker (erfassung.Erfassung) oder None
    netz: object = None        # Experiment Netz-Start (netzstart.NetzStart) oder None
    vorige: dict = field(default_factory=dict)   # Experiment Startregel "vorige": Steigung des letzten Cuts je Szenario
    cuts: object = None        # Callable[[], list[Cut]]: alle Mastercuts des Laufs (P1.2, P1.3)
    vorige_cut: dict = field(default_factory=dict)   # P1.2: zuletzt gewählter Cut je Szenario
    anker_mittel: dict = field(default_factory=dict)  # P1.4: Summe der gewählten Steigungen am laufenden Anker
    cut_index: dict = field(default_factory=dict)     # Mastercuts je Szenario, inkrementell aufgebaut
    verlauf: object = None     # P0.5: merkmale.Verlauf (Zustand für das Merkmalsrezept), gesetzt vom Solver
    komitee: object = None     # P0.5 Schritt 7: komitee.Komitee oder None


def status_name(code: int) -> str:
    return _STATUS.get(code, f"gurobi_status_{code}")


def _rel_tol(scale: float) -> float:
    """Toleranz für eigene Zulässigkeitsprüfungen primaler Punkte."""
    return 1e-6 * max(1.0, abs(scale))


# ---------------------------------------------------------------------------
# Duale LP-Zertifikate (B6.6), Gleichung (LP-certificate):
#   a = d^T alpha + D_max rho + sum_i min{0, -lam_i - u_i (mu_i + rho)}
# Rekonstruktion: nur Klemmen auf dual zulässige Werte, lambda unverändert.
# ---------------------------------------------------------------------------
def lp_certificate(inst: Instance, s: int, alpha, mu, rho, lam, feas: bool = False):
    alpha0, mu0, rho0 = np.asarray(alpha, float), np.asarray(mu, float), float(rho)
    if feas:
        # FEAS-LP: 0 <= alpha, mu <= 1 und mu_i >= alpha_j (keine Transportkosten)
        alpha_r = np.clip(alpha0, 0.0, 1.0)
        mu_r = np.maximum(np.clip(mu0, 0.0, 1.0), alpha_r.max(initial=0.0))
    else:
        # Kopie-LP: mu_i >= alpha_j - c_ij für alle j
        alpha_r = np.maximum(alpha0, 0.0)
        mu_r = np.maximum.reduce([np.zeros_like(mu0), mu0, (alpha_r[None, :] - inst.c).max(axis=1)])
    rho_r = max(rho0, 0.0)
    lam = np.asarray(lam, float)
    a = float(inst.d[s] @ alpha_r + inst.D_max * rho_r
              + np.minimum(0.0, -lam - inst.u * (mu_r + rho_r)).sum())
    repair = float(max(np.abs(alpha_r - alpha0).max(initial=0), np.abs(mu_r - mu0).max(initial=0),
                       abs(rho_r - rho0)))
    return a, repair


@dataclass
class LPResult:
    """Kopie-LP (kind='LP') oder FEAS-LP (kind='FEAS') an einem Anker."""
    kind: str
    scenario: int
    anchor: np.ndarray
    status: str
    runtime: float
    primal_value: float | None = None      # Q_s(anchor) bzw. V_s(anchor)
    intercept: float | None = None         # dualer Achsenabschnitt a
    slope: np.ndarray | None = None        # lambda (LP) bzw. beta (FEAS)
    certified_value: float | None = None   # a + slope @ anchor  (untere Schranke)
    primal_residual: float | None = None
    dual_repair: float | None = None
    ok: bool = False
    reason: str = ""
    # [K18] Messwerte und Duale (P2, P6); `detail` nur bei Ankerdurchläufen (P3, P9)
    work: float | None = None
    iterations: float | None = None
    alpha: np.ndarray | None = None
    mu: np.ndarray | None = None
    rho: float | None = None
    detail: dict | None = None

    def cut(self, model_hash: str) -> Cut:
        assert self.ok, "Cut nur aus primal-dual geprüftem LP"
        return Cut(self.scenario, self.kind, self.intercept, self.slope.copy(), self.anchor.copy(),
                   {"source": f"{self.kind}-LP", "model_sha256": model_hash,
                    "primal_value": self.primal_value, "dual_repair": self.dual_repair})


def _lp_detail(model: gp.Model, structure, x: np.ndarray) -> dict:
    """[K18] x^LP dünn (P3), Basisstatus und RHS-Sensitivität der Kopiegleichungen (P9).
    Nur Attribute des gelösten Modells lesen; die Basis bleibt unverändert."""
    idx = np.flatnonzero(x)
    out = {"x_idx": idx.astype(np.int32), "x_val": x.ravel()[idx]}
    try:
        out["copy_basis"] = np.asarray(model.getAttr("CBasis", structure.copy), np.int8)
        out["sa_low"] = get_values(model, "SARHSLow", structure.copy)
        out["sa_up"] = get_values(model, "SARHSUp", structure.copy)
    except gp.GurobiError:       # keine Basis/Sensitivität verfügbar -> Maske in der Erfassung
        pass
    return out


def _finish_lp(res: LPResult, inst: Instance, model: gp.Model, structure, feas: bool,
               detail: bool = False) -> LPResult:
    s, y = res.scenario, res.anchor
    x, z = structure.x_values(), structure.z_values()
    if detail:
        res.detail = _lp_detail(model, structure, x)
    load, served = x.sum(axis=1), x.sum(axis=0)
    if feas:
        v_dem, v_cap = structure.slack_values()
        served, load = served + v_dem, load - v_cap
    res.primal_residual = float(max(
        np.max(inst.d[s] - served, initial=0.0), np.max(load - inst.u * z, initial=0.0),
        inst.D_max - inst.u @ z, np.max(np.abs(z - y), initial=0.0), 0.0))
    res.primal_value = float(model.ObjVal)
    lam = structure.copy_duals()
    alpha, mu, rho = structure.duals()
    res.alpha, res.mu, res.rho = alpha, mu, rho
    a, repair = lp_certificate(inst, s, alpha, mu, rho, lam, feas=feas)
    res.intercept, res.slope, res.dual_repair = a, lam, repair
    res.certified_value = float(a + lam @ y)
    if res.primal_residual > _rel_tol(inst.D_max):
        res.reason = "primal_residual"
    elif abs(res.certified_value - res.primal_value) > eps_val(res.certified_value, res.primal_value):
        res.reason = "dual_value_mismatch"
    else:
        res.ok = True
    return res


def _solve_lp(structure, inst: Instance, s: int, anchor, time_limit: float, kind: str,
              detail: bool = False) -> LPResult:
    anchor = np.array(anchor, dtype=float)
    structure.set_scenario(s)
    structure.set_anchor(anchor)
    structure.set_time_limit(time_limit)
    model = structure.model
    model.Params.DualReductions = 1
    model.optimize()
    if model.Status == GRB.INF_OR_UNBD and time_limit > 0:
        # B4.9: einmal mit DualReductions=0 klären
        model.Params.DualReductions = 0
        model.optimize()
        model.Params.DualReductions = 1
    res = LPResult(kind, s, anchor, status_name(model.Status), model.Runtime,
                   work=model.Work, iterations=model.IterCount)
    if model.Status == GRB.OPTIMAL:
        return _finish_lp(res, inst, model, structure, feas=(kind == "FEAS"), detail=detail)
    res.reason = res.status
    return res


def solve_copy_lp(lp: CopyLP, s: int, anchor, time_limit: float, counters: Counters,
                  detail: bool = False) -> LPResult:
    counters.lp_solves += 1
    return _solve_lp(lp, lp.inst, s, anchor, time_limit, "LP", detail)


def solve_feas_lp(feas: FeasLP, s: int, anchor, time_limit: float, counters: Counters) -> LPResult:
    counters.feas_solves += 1
    return _solve_lp(feas, feas.inst, s, anchor, time_limit, "FEAS")


# ---------------------------------------------------------------------------
# Klassische Szenariobewertung (B4.2, B4.6): Kopie-LP, bei Unzulässigkeit FEAS-LP.
# Gibt das LP-Resultat und den klassischen Cut (oder None) zurück.
# ---------------------------------------------------------------------------
@dataclass
class ClassicOutcome:
    lp: LPResult
    feas: LPResult | None = None
    cut: Cut | None = None

    @property
    def complete(self) -> bool:
        """Szenario regulär bearbeitet (auch: echte Unzulässigkeit zertifiziert)."""
        return self.lp.ok or (self.feas is not None and self.feas.ok)

    @property
    def lp_optimal(self) -> bool:
        return self.lp.ok


def classic_evaluation(lp: CopyLP, feas: FeasLP, s: int, anchor, time_limit_fn,
                       counters: Counters, model_hash: str, detail: bool = False) -> ClassicOutcome:
    res = solve_copy_lp(lp, s, anchor, time_limit_fn(), counters, detail)
    if res.ok:
        return ClassicOutcome(res, cut=res.cut(model_hash))
    if res.status in ("infeasible", "inf_or_unbd"):
        fres = solve_feas_lp(feas, s, anchor, time_limit_fn(), counters)
        if fres.ok and fres.certified_value > 0:
            return ClassicOutcome(res, fres, fres.cut(model_hash))
        if fres.status == "time_limit":
            return ClassicOutcome(res, fres)
        raise RunAbort(Status.NUMERICAL_FAILURE,
                       f"Szenario {s}: LP-Status {res.status}, FEAS-LP ohne positives Zertifikat "
                       f"({fres.status}, {fres.reason})")
    if res.status == "time_limit":
        return ClassicOutcome(res)
    raise RunAbort(Status.NUMERICAL_FAILURE, f"Szenario {s}: Kopie-LP {res.status}/{res.reason}")


# ---------------------------------------------------------------------------
# Binäres Oracle (B3.4, B6.1): L = ObjBoundC, U nur bei SolCount > 0.
# ---------------------------------------------------------------------------
@dataclass
class OracleResult:
    scenario: int
    lam: np.ndarray
    fixed: tuple
    status: str
    runtime: float
    sol_count: int = 0
    mip_gap_param: float = 0.0
    bound: float | None = None          # L_s(lambda), zertifiziert
    incumbent: float | None = None      # U_s(lambda) = c^T x - lambda^T z (geprüfter Punkt)
    z: np.ndarray | None = None         # binärer Standortvektor des Incumbents
    cx: float | None = None             # Transportkosten c^T x des Incumbents
    point_ok: bool = False
    reason: str = ""
    # [K18] Aufwand (P6) und alle Lösungen des Pools (P1): (z, c^T x, Zielwert, Punkt geprüft)
    work: float | None = None
    nodes: float | None = None
    mip_gap: float | None = None        # erreichte Lücke (nur mit Lösung)
    pool: list = field(default_factory=list)

    @property
    def q_proven(self) -> bool:
        """c^T x = Q_s(z) ist belegt: optimal gelöst mit U = L (dann ist x bei festem z optimal)."""
        return (self.status == "optimal" and self.point_ok and self.bound is not None
                and self.incumbent - self.bound <= eps_val(self.bound, self.incumbent))

    def cut(self, kind: str, anchor: np.ndarray, model_hash: str) -> Cut | None:
        """(certified-cut): theta_s >= L + lambda^T y. Ohne endlichen L kein Cut."""
        if self.bound is None:
            return None
        return Cut(self.scenario, kind, float(self.bound), self.lam.copy(), np.array(anchor, float),
                   {"source": "binary_oracle", "model_sha256": model_hash, "status": self.status,
                    "bound": self.bound, "incumbent": self.incumbent,
                    "abs_gap": None if self.incumbent is None else self.incumbent - self.bound,
                    "fixed": list(self.fixed)})

    def value_at(self, anchor: np.ndarray) -> float | None:
        """Zertifizierter Cutwert am Anker: l = L + lambda^T y^k."""
        return None if self.bound is None else float(self.bound + self.lam @ anchor)

    def record(self) -> dict:
        return {"scenario": self.scenario, "status": self.status, "runtime": self.runtime,
                "L": self.bound, "U": self.incumbent, "sol_count": self.sol_count,
                "fixed": list(self.fixed), "mip_gap_param": self.mip_gap_param,
                "point_ok": self.point_ok, "reason": self.reason,
                "z": self.z, "cx": self.cx,     # Lösung des Oracles = PROX-Fläche [K17]
                "work": self.work, "nodes": self.nodes, "mip_gap": self.mip_gap,
                "pool_size": len(self.pool)}    # Pool-Lösungen selbst nur in der Ankerdatei [K18]


def _check_point(inst: Instance, s: int, z_raw: np.ndarray, x: np.ndarray, fixed: tuple):
    """Binären Punkt (x, z) des Oracles prüfen; liefert (z, c^T x) oder None."""
    z_bin = np.round(z_raw).astype(np.int8)
    tol = _rel_tol(inst.D_max)
    checks = (
        np.max(np.abs(z_raw - z_bin), initial=0.0) <= 1e-6,
        np.all(x.sum(axis=0) >= inst.d[s] - tol),
        np.all(x.sum(axis=1) <= inst.u * z_bin + tol),
        inst.u @ z_bin >= inst.D_max - tol,
        all(z_bin[i] == 1 for i in fixed),
    )
    return (z_bin, float((inst.c * x).sum())) if all(checks) else None


def _read_pool(oracle: BinaryOracle, s: int, fixed: tuple) -> list:
    """[K18] P1: alle Lösungen des Pools lesen (nur Abfrage, SolutionNumber danach zurück)."""
    model, inst, out = oracle.model, oracle.inst, []
    for k in range(model.SolCount):
        model.Params.SolutionNumber = k
        z_raw = get_values(model, "Xn", oracle.z)
        x = get_values(model, "Xn", oracle.x).reshape(inst.n, inst.m)
        point = _check_point(inst, s, z_raw, x, fixed)
        z = np.round(z_raw).astype(np.int8) if point is None else point[0]
        cx = float((inst.c * x).sum()) if point is None else point[1]
        out.append((z, cx, float(model.PoolObjVal), point is not None))
    model.Params.SolutionNumber = 0
    return out


def solve_oracle(oracle: BinaryOracle, s: int, lam, time_limit: float, mip_gap: float,
                 counters: Counters, fixed: tuple = ()) -> OracleResult:
    inst = oracle.inst
    # Bei jedem Aufruf alle Parameter explizit setzen (B2.4).
    oracle.set_scenario(s)
    oracle.set_lambda(lam)
    oracle.set_fixed(fixed)
    oracle.set_gap(mip_gap)
    oracle.set_time_limit(time_limit)
    model = oracle.model
    model.optimize()
    counters.milp_solves += 1
    res = OracleResult(s, oracle.lam.copy(), oracle.fixed, status_name(model.Status), model.Runtime,
                       sol_count=model.SolCount, mip_gap_param=mip_gap, work=model.Work,
                       nodes=model.NodeCount, mip_gap=model.MIPGap if model.SolCount > 0 else None)

    if model.Status in (GRB.INFEASIBLE, GRB.UNBOUNDED, GRB.INF_OR_UNBD):
        # B4.9: bei geprüften Daten unmöglich -> Diagnosefehler, kein Cut
        raise RunAbort(Status.NUMERICAL_FAILURE, f"Oracle Szenario {s}: Status {res.status}")
    if model.Status in _BOUND_STATUSES:
        bound = float(model.ObjBoundC)
        if math.isfinite(bound) and abs(bound) < GRB_INFINITY_LIKE:
            res.bound = bound

    if model.SolCount > 0:
        point = _check_point(inst, s, oracle.z_values(), oracle.x_values(), fixed)
        if point is not None:
            res.z, res.cx = point
            res.incumbent = float(res.cx - res.lam @ res.z)
            res.point_ok = True
        else:
            res.reason = "incumbent_check_failed"
        res.pool = _read_pool(oracle, s, fixed)
    if res.bound is not None and res.incumbent is not None \
            and res.bound > res.incumbent + eps_val(res.bound, res.incumbent):
        raise RunAbort(Status.NUMERICAL_FAILURE, f"Oracle Szenario {s}: L > U ({res.bound}, {res.incumbent})")
    return res


# ---------------------------------------------------------------------------
# Vollständige UB-Bewertung eines binären Vektors (B6.2, B4.9, E2).
# ---------------------------------------------------------------------------
@dataclass
class CandidateEvaluation:
    y: np.ndarray
    complete: bool
    ub: float | None
    results: list = field(default_factory=list)   # ClassicOutcome je bearbeitetem Szenario
    discarded: bool = False
    reason: str = ""


def evaluate_candidate(inst: Instance, lp: CopyLP, feas: FeasLP, y_bin, time_limit_fn,
                       counters: Counters, model_hash: str,
                       discard_above: float = math.inf) -> CandidateEvaluation:
    """UB(y) = f^T y + sum_s p_s Q_s(y) über *alle* Szenarien.

    `discard_above`: frühzeitige Verwerfung, sobald die sichere untere Teilsumme
    f^T y + sum p_s (zertifizierter LP-Wert) die Grenze erreicht (B7.3).
    """
    y = np.asarray(y_bin, dtype=float)
    ev = CandidateEvaluation(y=y, complete=False, ub=None)
    if inst.u @ y < inst.D_max - _rel_tol(inst.D_max):
        ev.reason = "capacity_infeasible"
        return ev
    upper = float(inst.f @ y)
    lower = upper
    for s in range(inst.S):
        out = classic_evaluation(lp, feas, s, y, time_limit_fn, counters, model_hash)
        ev.results.append(out)
        if not out.complete:
            ev.reason = "incomplete_" + out.lp.status
            return ev
        if not out.lp_optimal:
            ev.reason = "scenario_infeasible"
            return ev
        upper += inst.p[s] * out.lp.primal_value
        lower += inst.p[s] * out.lp.certified_value
        if lower >= discard_above:
            ev.discarded, ev.reason = True, "discarded_by_lower_partial_sum"
            return ev
    ev.complete, ev.ub = True, upper
    return ev


# ---------------------------------------------------------------------------
# Kontinuierlicher Master mit dualer LB-Rekonstruktion (B6.6):
#   LB = b^T pi + sum_i min{0, f_i - (A_y^T pi)_i},  pi >= 0,
#   sum der pi der Optimalitätszeilen je Szenario <= p_s.
# ---------------------------------------------------------------------------
@dataclass
class MasterResult:
    status: str
    runtime: float
    y: np.ndarray | None = None
    theta: np.ndarray | None = None
    objective: float | None = None
    lower_bound: float | None = None   # zertifiziert; None = keine neue Zahl
    ok: bool = False
    reason: str = ""
    # [K18] Duale aller Cut-Zeilen in Einfügereihenfolge (P7), Kapazitätsdual, reduzierte
    # Kosten von y und Aufwand (P8)
    pi_rows: np.ndarray | None = None
    pi_cap: float | None = None
    rc_y: np.ndarray | None = None
    work: float | None = None
    iterations: float | None = None


def master_certificate(master: Master, pi_cap: float, pi_rows: np.ndarray) -> float:
    inst = master.inst
    pi_cap = max(float(pi_cap), 0.0)
    pi = np.maximum(np.asarray(pi_rows, float), 0.0)
    scen = np.array([-1 if c.is_feasibility else c.scenario for c in master.cuts], dtype=int)
    for s in range(inst.S):
        mask = scen == s
        total = pi[mask].sum()
        if total > inst.p[s]:
            pi[mask] *= inst.p[s] / total
    b = inst.D_max * pi_cap + sum(c.intercept * w for c, w in zip(master.cuts, pi))
    Ay_pi = inst.u * pi_cap
    if master.cuts:
        slopes = np.vstack([c.slope for c in master.cuts])
        Ay_pi = Ay_pi - slopes.T @ pi
    return float(b + np.minimum(0.0, inst.f - Ay_pi).sum())


def solve_master_lp(master: Master, time_limit: float, counters: Counters) -> MasterResult:
    model = master.model
    master.set_time_limit(time_limit)
    model.optimize()
    counters.master_solves += 1
    res = MasterResult(status_name(model.Status), model.Runtime, work=model.Work,
                       iterations=model.IterCount)
    if model.Status != GRB.OPTIMAL:
        if model.Status == GRB.INFEASIBLE:
            raise RunAbort(Status.INFEASIBLE, "kontinuierlicher Master unzulässig")
        res.reason = res.status
        return res
    res.y = np.clip(master.y_values(), 0.0, 1.0)
    res.theta = master.theta_values()
    res.objective = float(model.ObjVal)
    pi_rows = np.asarray(model.getAttr("Pi", master.rows), float) if master.rows else np.zeros(0)
    res.pi_rows, res.pi_cap = pi_rows, float(master.capacity.Pi)
    res.rc_y = get_values(model, "RC", master.y)
    lb = master_certificate(master, master.capacity.Pi, pi_rows)
    if math.isfinite(lb) and abs(lb - res.objective) <= eps_val(lb, res.objective):
        res.lower_bound, res.ok = lb, True
    else:
        res.reason = f"master_dual_mismatch ({lb} vs {res.objective})"
    return res
