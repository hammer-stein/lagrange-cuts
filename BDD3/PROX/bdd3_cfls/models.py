"""Solvermodelle mit stabilen Variablen-/Zeilenreferenzen (S2, S3; B2.4).

Je Lauf existiert genau ein wiederverwendbares Exemplar von Kopie-LP, FEAS-LP
und binärem Oracle. Beim Szenariowechsel ändert sich nur die Nachfrage-RHS
(c und u sind szenariounabhängig). Lösen und Prüfen der Resultate erfolgt in
`oracles.py`; hier werden Modelle nur gebaut und parametrisiert.

Vorzeichenkonvention (B3.1): alle Szenariozeilen in der Form ">=":
    Nachfrage         sum_i x_ij           >= d_j        Dual alpha_j >= 0
    Kapazität        -sum_j x_ij + u_i z_i >= 0          Dual mu_i    >= 0
    Gesamtkapazität   u^T z                >= D_max      Dual rho     >= 0
    Kopie (nur LP)    z_i                  =  y_i^k      Dual lambda_i (frei)
Gurobis Pi einer Gleichung ist die Ableitung des Optimalwerts nach ihrer RHS,
also genau die Steigung lambda bezüglich y^k.

Technik: klassische Term-API (Listen von Var/Constr), damit außer NumPy keine
weitere Abhängigkeit nötig ist; Attribute werden blockweise gelesen/gesetzt.
"""
from __future__ import annotations

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .cuts import Cut, add_cut_to_model
from .data import Instance
from .results import FEASIBILITY_TOL, INT_FEAS_TOL, OPTIMALITY_TOL, Config


# ---------------------------------------------------------------------------
# Hilfen für blockweisen Attributzugriff.
# ---------------------------------------------------------------------------
def get_values(model: gp.Model, attr: str, items: list) -> np.ndarray:
    return np.asarray(model.getAttr(attr, items), dtype=float)


def set_values(model: gp.Model, attr: str, items: list, values) -> None:
    model.setAttr(attr, items, [float(v) for v in np.ravel(values)])


# ---------------------------------------------------------------------------
# Solverumgebungen: Master und Unterprobleme getrennt (B4.8).
# ---------------------------------------------------------------------------
LIZENZ_WARTEN = 6 * 3600.0   # so lange wird auf einen nicht erreichbaren Lizenz-/Token-Server gewartet (s)
LIZENZ_TAKT = 60.0


def start_env(env: gp.Env) -> gp.Env:
    """env.start() mit Warten auf den Lizenzserver: Ist er (z. B. bei einer Netzstörung) nicht erreichbar,
    wird alle LIZENZ_TAKT s neu versucht, höchstens LIZENZ_WARTEN s lang. Ändert keine Ergebnisse."""
    import sys
    import time
    t0 = time.time()
    while True:
        try:
            env.start()
            return env
        except gp.GurobiError as e:
            lizenz = e.errno == GRB.Error.NO_LICENSE or "token server" in str(e).lower()
            if not lizenz or time.time() - t0 > LIZENZ_WARTEN:
                raise
            print(f"Lizenzserver nicht erreichbar, neuer Versuch in {LIZENZ_TAKT:.0f} s: {e}", file=sys.stderr, flush=True)
            time.sleep(LIZENZ_TAKT)


def make_env(cfg: Config, logfile: str = "") -> gp.Env:
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 1 if logfile else 0)
    if logfile:
        env.setParam("LogFile", logfile)
        env.setParam("LogToConsole", 0)
    return start_env(env)


def apply_common_params(model: gp.Model, cfg: Config) -> None:
    """Einheitliche Parameter für jedes Modell (B6.5, B6.7)."""
    model.Params.Threads = cfg.threads
    model.Params.Seed = cfg.seed
    model.Params.FeasibilityTol = FEASIBILITY_TOL
    model.Params.OptimalityTol = OPTIMALITY_TOL
    model.Params.IntFeasTol = INT_FEAS_TOL
    model.Params.SoftMemLimit = cfg.soft_mem_gb


# ---------------------------------------------------------------------------
# Gemeinsame physische Szenariostruktur: x >= 0, z in [0,1], drei Zeilengruppen.
# x wird als flache Liste in Reihenfolge (i, j) gehalten -> reshape(n, m).
# ---------------------------------------------------------------------------
class _ScenarioStructure:
    def __init__(self, inst: Instance, env: gp.Env, name: str, cfg: Config,
                 binary_z: bool = False, slacks: bool = False):
        self.inst = inst
        self.scenario: int | None = None
        n, m = inst.n, inst.m
        md = self.model = gp.Model(name, env=env)
        apply_common_params(md, cfg)
        self.x = [md.addVar(lb=0.0, name=f"x[{i},{j}]") for i in range(n) for j in range(m)]
        X = [self.x[i * m:(i + 1) * m] for i in range(n)]
        vtype = GRB.BINARY if binary_z else GRB.CONTINUOUS
        self.z = [md.addVar(lb=0.0, ub=1.0, vtype=vtype, name=f"z[{i}]") for i in range(n)]
        # FEAS-LP: je Nachfrage- und Standortkapazitätszeile ein eigener Schlupf (B3.3)
        self.v_dem = [md.addVar(lb=0.0, name=f"v_dem[{j}]") for j in range(m)] if slacks else None
        self.v_cap = [md.addVar(lb=0.0, name=f"v_cap[{i}]") for i in range(n)] if slacks else None
        self.demand = [md.addLConstr(gp.quicksum(X[i][j] for i in range(n))
                                     + (self.v_dem[j] if slacks else 0), GRB.GREATER_EQUAL, 0.0,
                                     name=f"demand[{j}]") for j in range(m)]
        self.capacity = [md.addLConstr(-gp.quicksum(X[i]) + float(inst.u[i]) * self.z[i]
                                       + (self.v_cap[i] if slacks else 0), GRB.GREATER_EQUAL, 0.0,
                                       name=f"capacity[{i}]") for i in range(n)]
        self.total = md.addLConstr(gp.LinExpr(inst.u.tolist(), self.z), GRB.GREATER_EQUAL,
                                   float(inst.D_max), name="total_capacity")

    # -- Parametrisierung -------------------------------------------------
    def set_scenario(self, s: int) -> None:
        set_values(self.model, "RHS", self.demand, self.inst.d[s])
        self.scenario = s

    def set_time_limit(self, seconds: float) -> None:
        self.model.Params.TimeLimit = max(seconds, 0.0)

    # -- Ablesen -----------------------------------------------------------
    def x_values(self) -> np.ndarray:
        return get_values(self.model, "X", self.x).reshape(self.inst.n, self.inst.m)

    def z_values(self) -> np.ndarray:
        return get_values(self.model, "X", self.z)

    def duals(self) -> tuple[np.ndarray, np.ndarray, float]:
        """(alpha, mu, rho) der drei physischen Zeilengruppen."""
        md = self.model
        return get_values(md, "Pi", self.demand), get_values(md, "Pi", self.capacity), float(self.total.Pi)


class _WithCopy(_ScenarioStructure):
    """Mixin-Teil für Kopiegleichungen z = y^k (Kopie-LP und FEAS-LP)."""

    def _add_copy(self):
        self.copy = [self.model.addLConstr(self.z[i], GRB.EQUAL, 0.0, name=f"copy[{i}]")
                     for i in range(self.inst.n)]

    def set_anchor(self, y: np.ndarray) -> None:
        set_values(self.model, "RHS", self.copy, y)

    def copy_duals(self) -> np.ndarray:
        return get_values(self.model, "Pi", self.copy)


class CopyLP(_WithCopy):
    """(LP-copy): min c^T x  bei (x,z) in X_s^LP und z = y^k (B3.1)."""

    def __init__(self, inst: Instance, env: gp.Env, cfg: Config):
        super().__init__(inst, env, "copy_lp", cfg)
        self._add_copy()
        self.model.setObjective(gp.LinExpr(inst.c.ravel().tolist(), self.x), GRB.MINIMIZE)
        self.model.Params.Method = 1  # dualer Simplex: Basis und Dualwerte


class FeasLP(_WithCopy):
    """(FEAS-LP): min 1^T v mit stetigen x, z, v und z = y^k (B3.3)."""

    def __init__(self, inst: Instance, env: gp.Env, cfg: Config):
        super().__init__(inst, env, "feas_lp", cfg, slacks=True)
        self._add_copy()
        self.model.setObjective(gp.quicksum(self.v_dem) + gp.quicksum(self.v_cap), GRB.MINIMIZE)
        self.model.Params.Method = 1

    def slack_values(self) -> tuple[np.ndarray, np.ndarray]:
        return get_values(self.model, "X", self.v_dem), get_values(self.model, "X", self.v_cap)


class BinaryOracle(_ScenarioStructure):
    """(L-oracle): min c^T x - lambda^T z über X_s^IP, alle z binär, ohne
    Kopiegleichungen und ohne f-Kosten (B3.4, B2.4)."""

    def __init__(self, inst: Instance, env: gp.Env, cfg: Config):
        super().__init__(inst, env, "oracle", cfg, binary_z=True)
        self.model.setObjective(gp.LinExpr(inst.c.ravel().tolist(), self.x), GRB.MINIMIZE)
        self.lam = np.zeros(inst.n)
        self.fixed: tuple = ()

    def set_lambda(self, lam: np.ndarray) -> None:
        # Ziel c^T x - lambda^T z: nur die z-Koeffizienten ändern sich.
        self.lam = np.array(lam, dtype=float)
        set_values(self.model, "Obj", self.z, -self.lam)

    def set_fixed(self, fixed: tuple) -> None:
        """E1: z_i = 1 für i in `fixed`; vorher immer alle Bounds auf [0,1] zurück."""
        lb = np.zeros(self.inst.n)
        lb[list(fixed)] = 1.0
        set_values(self.model, "LB", self.z, lb)
        set_values(self.model, "UB", self.z, np.ones(self.inst.n))
        self.fixed = tuple(sorted(int(i) for i in fixed))

    def set_gap(self, mip_gap: float) -> None:
        self.model.Params.MIPGap = mip_gap
        self.model.Params.MIPGapAbs = 0.0


# ---------------------------------------------------------------------------
# Master (B2.2): min f^T y + sum_s p_s theta_s, u^T y >= D_max, theta_s >= 0.
# Der Master hält eine Liste seiner Cuts; daraus entsteht das LB-Zertifikat
# (B6.6) und am Wurzelende der binäre Master (B4.8 Punkt 5).
# ---------------------------------------------------------------------------
class Master:
    def __init__(self, inst: Instance, env: gp.Env, cfg: Config, binary: bool,
                 cuts: list[Cut] | None = None):
        self.inst = inst
        self.binary = binary
        md = self.model = gp.Model("master_mip" if binary else "master_lp", env=env)
        apply_common_params(md, cfg)
        vtype = GRB.BINARY if binary else GRB.CONTINUOUS
        self.y = [md.addVar(lb=0.0, ub=1.0, vtype=vtype, obj=float(inst.f[i]), name=f"y[{i}]")
                  for i in range(inst.n)]
        self.theta = [md.addVar(lb=0.0, obj=float(inst.p[s]), name=f"theta[{s}]")
                      for s in range(inst.S)]
        md.ModelSense = GRB.MINIMIZE
        self.capacity = md.addLConstr(gp.LinExpr(inst.u.tolist(), self.y), GRB.GREATER_EQUAL,
                                      float(inst.D_max), name="total_capacity")
        self.cuts: list[Cut] = []
        self.rows: list[gp.Constr] = []
        if not binary:
            md.Params.Method = 1
        for cut in cuts or []:
            self.add_cut(cut)

    def add_cut(self, cut: Cut) -> None:
        self.rows.append(add_cut_to_model(self.model, self.y, self.theta, cut))
        self.cuts.append(cut)

    def y_values(self) -> np.ndarray:
        return get_values(self.model, "X", self.y)

    def theta_values(self) -> np.ndarray:
        return get_values(self.model, "X", self.theta)

    def set_time_limit(self, seconds: float) -> None:
        self.model.Params.TimeLimit = max(seconds, 0.0)

    def dispose(self) -> None:
        self.model.dispose()
