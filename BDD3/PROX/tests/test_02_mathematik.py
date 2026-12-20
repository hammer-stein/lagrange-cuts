"""Mathematischer Kern (Abschnitt 10.1; B3.1–B3.5, B5.2, B6.1, B6.6) an kleinen Fällen.

Referenzen stammen aus `referenzmodell.py` (direkte LPs/Enumeration), nicht aus
den getesteten Modellen.
"""
import gurobipy as gp
import numpy as np
import pytest
from gurobipy import GRB

from bdd3_cfls.cuts import violation
from bdd3_cfls.data import diagnostic_without_total_capacity, make_instance, make_synthetic
from bdd3_cfls.lagrangian import ProxModel
from bdd3_cfls.models import Master
from bdd3_cfls.oracles import (classic_evaluation, master_certificate, solve_copy_lp,
                               solve_feas_lp, solve_master_lp, solve_oracle)
from bdd3_cfls.results import Config, Counters
from conftest import make_workspace
from referenzmodell import binary_points, extensive_form, inner_minimum, transport_value

TOL = 1e-6


def random_master_points(inst, rng, k):
    """Fraktionale Punkte in Y^LP = {y in [0,1]^n : u^T y >= D_max}."""
    pts = []
    while len(pts) < k:
        y = rng.uniform(0, 1, inst.n)
        if inst.u @ y >= inst.D_max:
            pts.append(y)
    return pts


# --- Kopie-LP und klassischer LP-Cut (B3.1, B3.2, B6.6) ----------------------
def test_kopie_lp_gleich_transport_lp(ws, small, rng):
    for y in random_master_points(small, rng, 10) + [np.ones(small.n)]:
        for s in range(small.S):
            res = solve_copy_lp(ws.lp, s, y, 60, ws.counters)
            assert res.ok
            assert res.primal_value == pytest.approx(transport_value(small, s, y), abs=TOL)


def test_lp_cut_gleichheit_am_anker_und_unterschaetzung(ws, small, rng):
    anchors = random_master_points(small, rng, 6)
    grid = random_master_points(small, rng, 60) + list(binary_points(small))
    for y0 in anchors:
        for s in range(small.S):
            cut = solve_copy_lp(ws.lp, s, y0, 60, ws.counters).cut(ws.model_hash)
            assert cut.value(y0) == pytest.approx(transport_value(small, s, y0), abs=TOL)
            for y in grid:   # gültige Unterschätzung der LP-Wertfunktion auf Y^LP
                assert cut.value(y) <= transport_value(small, s, y) + TOL


# --- Ganzzahliges Oracle, SB und Lagrange-Cuts (B3.4, B3.5) ------------------
def test_sb_dominiert_lp_und_gleichheit_am_binaeren_anker(ws, small, rng):
    for y0 in random_master_points(small, rng, 4) + [next(binary_points(small))]:
        is_binary = np.all(np.isin(y0, (0, 1)))
        for s in range(small.S):
            lp = solve_copy_lp(ws.lp, s, y0, 60, ws.counters)
            o = solve_oracle(ws.oracle, s, lp.slope, 60, 0.0, ws.counters)
            sb, cl = o.cut("SB", y0, ws.model_hash), lp.cut(ws.model_hash)
            assert np.array_equal(sb.slope, cl.slope)                 # Steigung fest
            assert sb.value(y0) >= cl.value(y0) - TOL                 # SB >= paralleler LP-Cut
            if is_binary:
                assert sb.value(y0) == pytest.approx(cl.value(y0), abs=TOL)


def test_beliebiges_lambda_cut_unter_q_an_allen_binaeren_punkten(ws, small, rng):
    pts = list(binary_points(small))
    for _ in range(8):
        lam = rng.normal(0, 200, small.n)
        for s in range(small.S):
            o = solve_oracle(ws.oracle, s, lam, 60, 0.0, ws.counters)
            assert o.bound == pytest.approx(inner_minimum(small, s, lam), abs=1e-5)
            cut = o.cut("LAGRANGE", np.ones(small.n), ws.model_hash)
            for y in pts:
                assert cut.value(y) <= transport_value(small, s, y) + TOL


def test_vorzeitig_beendetes_oracle_bound_gueltig_incumbent_getrennt(rng):
    inst = make_synthetic(n=8, m=10, S=2, seed=7)
    w = make_workspace(inst)
    pts = list(binary_points(inst))
    for lam in (rng.normal(0, 300, inst.n) for _ in range(3)):
        o = solve_oracle(w.oracle, 0, lam, 60, 0.5, w.counters)    # grober innerer Gap
        assert o.bound is not None and o.incumbent is not None
        assert o.bound <= o.incumbent + 1e-9
        cut = o.cut("LAGRANGE", np.ones(inst.n), w.model_hash)
        assert cut.intercept == o.bound                             # nie aus dem Incumbent
        for y in pts:
            assert cut.value(y) <= transport_value(inst, 0, y) + TOL
    w.env.dispose()


def test_verschobene_und_unverschobene_darstellung_identisch(ws, small, rng):
    y0 = random_master_points(small, rng, 1)[0]
    lam = rng.normal(0, 100, small.n)
    o = solve_oracle(ws.oracle, 1, lam, 60, 0.0, ws.counters)
    ws.oracle.model.ObjCon = float(lam @ y0)     # Ziel c^T x - lam^T (z - y^k)
    ws.oracle.model.optimize()
    shifted = ws.oracle.model.ObjBoundC
    ws.oracle.model.ObjCon = 0.0
    for y in random_master_points(small, rng, 5):
        assert shifted + lam @ (y - y0) == pytest.approx(o.bound + lam @ y, abs=1e-6)


def test_prox_flaeche_ist_obere_schranke_an_D(ws, small, rng):
    y0 = random_master_points(small, rng, 1)[0]
    s = 0
    surfaces = []
    for lam in rng.normal(0, 150, (4, small.n)):
        o = solve_oracle(ws.oracle, s, lam, 60, 0.0, ws.counters)
        surfaces.append((o.cx, o.z.astype(float)))
    for lam in rng.normal(0, 150, (6, small.n)):
        D = inner_minimum(small, s, lam) + lam @ y0
        for cx, z in surfaces:
            assert D <= cx + (y0 - z) @ lam + 1e-6


def test_prox_qp_endlich_trotz_unbeschraenktem_dualproblem():
    """B5.1: drei Standorte mit Kapazität 2, Nachfrage 3, y = 0,5 je Standort."""
    inst = make_instance("toy_unbounded", f=[1, 1, 1], u=[2, 2, 2], c=np.ones((3, 1)),
                         r_raw=[[3.0]])
    w = make_workspace(inst)
    y0 = np.full(3, 0.5)
    lp = solve_copy_lp(w.lp, 0, y0, 60, w.counters)
    o = solve_oracle(w.oracle, 0, lp.slope, 60, 0.0, w.counters)
    prox = ProxModel(w, y0, (), lp.slope)
    prox.add_surface(o.cx, o.z.astype(float))
    lam = prox.solve(lp.slope, 0.01 / 2, 60)
    assert lam is not None and np.all(np.isfinite(lam))
    # entlang lambda = -a*1 wächst D mindestens linear (a/2): unbeschränkt
    vals = [inner_minimum(inst, 0, -a * np.ones(3)) + (-a * np.ones(3)) @ y0 for a in (10, 100, 1000)]
    assert vals[2] - vals[1] >= (1000 - 100) / 2 - 1e-6 and vals[1] > vals[0]
    w.env.dispose()


# --- Spielbeispiel §9: Vorzeichenkonvention von Gurobis Pi -------------------
def _toy_lp(y):
    m = gp.Model(); m.Params.OutputFlag = 0
    x = m.addVar(lb=0); z = m.addVar(lb=0, ub=1)
    for a, b, rhs in ((1, 15, 8), (3, 10, 13), (1, 10, 7), (2, -10, -1), (2, -70, -49)):
        m.addConstr(a * x + b * z >= rhs)
    cp = m.addConstr(z == y)
    m.setObjective(x); m.optimize()
    return m.ObjVal, cp.Pi


def _toy_g(lam):
    vals = []
    for z in (0, 1):
        m = gp.Model(); m.Params.OutputFlag = 0
        x = m.addVar(lb=0)
        for a, b, rhs in ((1, 15, 8), (3, 10, 13), (1, 10, 7), (2, -10, -1), (2, -70, -49)):
            m.addConstr(a * x + b * z >= rhs)
        m.setObjective(x); m.optimize()
        vals.append(m.ObjVal - lam * z)
    return min(vals)


def test_spielbeispiel_algebraische_referenzwerte():
    q, lam = _toy_lp(0.65)
    assert q == pytest.approx(2.75) and lam == pytest.approx(5.0)     # Pi = Steigung bzgl. y^k
    assert q + lam * (0 - 0.65) == pytest.approx(-0.5)                # LP-Cut theta >= -0,5 + 5y
    assert _toy_g(5.0) == pytest.approx(5.5)                          # SB-Cut theta >= 5,5 + 5y
    assert _toy_g(5.0) - (q - lam * 0.65) == pytest.approx(6.0)       # Anhebung 6 (nicht 6,125)
    assert _toy_g(5.0) + 5 * 0.65 == pytest.approx(8.75)
    assert _toy_g(2.5) == pytest.approx(8.0)                          # Lagrange-Cut 8 + 2,5y
    assert _toy_g(2.5) + 2.5 * 0.65 == pytest.approx(9.625)
    assert _toy_lp(0.0)[0] == pytest.approx(8.0) and _toy_lp(1.0)[0] == pytest.approx(10.5)


# --- Klassischer Zulässigkeits-Cut (B3.3), isolierter Diagnosefall -----------
def test_feas_cut_gueltig_und_schneidet_ab():
    inst = diagnostic_without_total_capacity(make_synthetic(n=5, m=6, S=2, seed=2))
    w = make_workspace(inst)
    y0 = np.zeros(inst.n); y0[np.argmin(inst.u)] = 0.5         # zu wenig Kapazität
    out = classic_evaluation(w.lp, w.feas, 0, y0, w.time_left, w.counters, w.model_hash)
    assert out.lp.status in ("infeasible", "inf_or_unbd") and out.cut.kind == "FEAS"
    fres = solve_feas_lp(w.feas, 0, y0, 60, w.counters)
    assert fres.certified_value == pytest.approx(fres.primal_value, abs=1e-7) and fres.primal_value > 0
    assert violation(out.cut, y0, np.zeros(inst.S))[2]
    for y in binary_points(inst, total_capacity=False):
        if np.isfinite(transport_value(inst, 0, y)):
            assert out.cut.value(y) <= 1e-6          # gültig für alle zulässigen Punkte
    w.env.dispose()


# --- Master-Zertifikat (B6.6) und einmalige Gewichtung -----------------------
def test_master_lb_zertifikat(ws, small, rng):
    master = Master(small, ws.env, Config(), binary=False)
    C = Counters()
    for y0 in random_master_points(small, rng, 4):
        for s in range(small.S):
            master.add_cut(solve_copy_lp(ws.lp, s, y0, 60, C).cut(ws.model_hash))
        res = solve_master_lp(master, 60, C)
        assert res.ok and res.lower_bound == pytest.approx(res.objective, abs=1e-7)
        # gestörte Dualwerte liefern weiterhin eine gültige (schwächere) Schranke
        pi = np.asarray(master.model.getAttr("Pi", master.rows)) * rng.uniform(0.5, 1.5, len(master.rows))
        assert master_certificate(master, master.capacity.Pi, pi) <= res.objective + 1e-7
    zstar, _ = extensive_form(small)
    assert res.lower_bound <= zstar + 1e-7
    master.dispose()
