"""Originaldaten (B6.8, B7.6 Punkt 6): Referenzzertifikate und Originalgröße n=25.

cap101–104 haben 25 Standorte; ein Szenariomodell (1.275 Variablen) passt noch
in die eingeschränkte Lizenz. Die 50-Standort-Gruppen prüft test_00 (Lizenztor).
"""
import numpy as np
import pytest

from bdd3_cfls.data import load_bodur, load_reference
from bdd3_cfls.oracles import solve_copy_lp, solve_oracle
from bdd3_cfls.reference import (evaluate_reference_solution, reference_gaps,
                                 verify_reference_certificate)
from conftest import make_workspace

REFERENCED = ("cap101", "cap102", "cap103", "cap104")


@pytest.mark.parametrize("name", REFERENCED)
def test_referenzzertifikat_rational_und_im_szenariomodell(name):
    ref = load_reference(name)
    assert verify_reference_certificate(ref)["ok"]
    inst, _ = load_bodur(name)
    w = make_workspace(inst)
    res = evaluate_reference_solution(w, ref)
    w.env.dispose()
    assert res["ok"], res


def test_originalszenarien_zertifikate_konsistent():
    inst, _ = load_bodur("cap101")
    w = make_workspace(inst)
    y = np.full(inst.n, min(1.0, 1.2 * inst.D_max / inst.u.sum()))   # fraktionaler Punkt in Y^LP
    for s in range(inst.S):
        res = solve_copy_lp(w.lp, s, y, 60, w.counters)
        assert res.ok, (s, res.reason)
    o = solve_oracle(w.oracle, res.scenario, res.slope, 60, 0.0, w.counters)   # SB am selben Szenario
    assert o.bound is not None and o.point_ok and o.value_at(y) >= res.certified_value - 1e-6
    w.env.dispose()


def test_referenzluecken_als_intervalle():
    ref = load_reference("cap101")
    gaps = reference_gaps(ref, lb_root=700000.0, ub=float(ref.upper))
    lo, hi = gaps["root_lb_gap"]["interval"]
    assert lo <= hi and lo == pytest.approx(100 * (1 - 700000 / 733827.3167666), rel=1e-9)
    assert gaps["root_ub_gap"]["interval"][0] == pytest.approx(0.0, abs=1e-9)
    assert reference_gaps(ref, 700000.0, float("inf"))["root_ub_gap"] == "keine zulässige Lösung"
    assert reference_gaps(load_reference("cap111"), 1.0, 2.0)["status"] == "unknown"
