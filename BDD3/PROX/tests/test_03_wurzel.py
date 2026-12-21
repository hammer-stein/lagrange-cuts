"""Wurzelverfahren (S4, S5; B4.1–B4.5, B5.3–B5.5): Phasen, Stagnation, Budget, PROX-Zustand."""
import numpy as np
import pytest

from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.data import make_synthetic
from bdd3_cfls.lagrangian import local_search
from bdd3_cfls.oracles import solve_copy_lp
from bdd3_cfls.results import Config, ResourceProfile, Status
from conftest import make_workspace
from referenzmodell import binary_points, extensive_form, transport_value

SEEDS = (0, 1, 2)


def assert_cuts_valid(inst, cuts):
    """Jeder Cut liegt an allen binären zulässigen Punkten unter Q_s (bzw. <= 0)."""
    q = {(s, tuple(y)): transport_value(inst, s, y) for y in binary_points(inst) for s in range(inst.S)}
    for cut in cuts:
        for (s, y), val in q.items():
            if cut.is_feasibility:
                assert cut.value(np.array(y)) <= 1e-6
            elif s == cut.scenario:
                assert cut.value(np.array(y)) <= val + 1e-6, cut.kind


@pytest.mark.parametrize("seed", SEEDS)
def test_root_only_alle_phasen_gueltige_cuts(seed):
    inst = make_synthetic(n=6, m=8, S=4, seed=seed)
    solver = BDD3Solver(inst, Config.build("core", "correctness", root_only=True))
    sm = solver.run()
    zstar, _ = extensive_form(inst)
    assert sm["status"] in (Status.COMPLETED_ROOT, Status.GAP_REACHED)
    if sm["status"] == Status.COMPLETED_ROOT:
        assert [p for p in sm["phases"]] == ["LP", "SB", "LAGRANGE"]
        assert all(sm["phases"][p]["end_reason"] == "stagnation" for p in sm["phases"])
        assert sm["tree"] == {}                                   # kein Baum bei Root-only
    assert sm["lb_root"] <= zstar + 1e-6 <= sm["ub"] + 2e-6
    assert_cuts_valid(inst, solver.cuts)
    # LB monoton entlang der Iterationen
    lbs = [e["lb_after"] for e in solver.log.events if e["event"] == "iteration"]
    assert all(b >= a - 1e-9 for a, b in zip(lbs, lbs[1:]))


def test_stagnation_drei_iterationen_und_phasenwechsel():
    inst = make_synthetic(n=6, m=8, S=4, seed=5)
    solver = BDD3Solver(inst, Config.build("bdd3_extensions", "correctness", root_only=True,
                                           e2=False))
    solver.run()
    iters = [e for e in solver.log.events if e["event"] == "iteration"]
    for phase in ("LP", "SB", "LAGRANGE"):
        seq = [e for e in iters if e["phase"] == phase]
        skipped = any(e["event"] == "skip_identical" and e["phase"] == phase for e in solver.log.events)
        if not skipped:
            assert seq[-1]["stagnation"] == 3
            assert [e["stagnation"] for e in seq[-3:]] == [1, 2, 3]
    # neue Multiplikatorsuche je Anker und Szenario: t beginnt immer bei 0
    inner = [e for e in solver.log.events if e["event"] == "inner" and e["anchor_id"].startswith("LAGRANGE")]
    starts = {(e["anchor_id"], e["scenario"]) for e in inner if e["t"] == 0}
    assert starts == {(e["anchor_id"], e["scenario"]) for e in inner}
    assert all(e["t"] <= 10 for e in inner)


def test_wurzelbudget_bricht_phase_ab_und_baum_folgt():
    inst = make_synthetic(n=7, m=9, S=4, seed=11)
    # Budget deutlich unter der Wurzeldauer (~0,05 s), damit der Abbruch sicher in der Wurzel liegt
    prof = ResourceProfile("test_root_budget", total_seconds=60.0, root_seconds=0.01,
                           global_gap=0.0, root_only=False)
    sm = BDD3Solver(inst, Config.build("core", resource_profile=prof)).run()
    reasons = [p["end_reason"] for p in sm["phases"].values()]
    assert reasons[-1] == "root_budget"               # budgetbedingter Phasenabbruch, keine Stagnation
    assert sm["status"] == Status.GAP_REACHED and sm["tree"]["callback_clean"]
    assert sm["ub"] == pytest.approx(extensive_form(inst)[0], abs=1e-6)


def test_lokale_suche_rueckfall_und_zustand(rng):
    inst = make_synthetic(n=6, m=8, S=3, seed=2)
    w = make_workspace(inst, Config())
    y0 = np.full(inst.n, min(1.0, 1.2 * inst.D_max / inst.u.sum()))
    for s in range(inst.S):
        lp = solve_copy_lp(w.lp, s, y0, 60, w.counters)
        classic = lp.cut(w.model_hash)
        out = local_search(w, s, y0, f"test-{s}", lp, classic)
        assert out.best.value_at_anchor() >= classic.value_at_anchor() - 1e-9
        assert out.updates <= 10 and len(out.oracle_results) == out.updates + 1
        assert out.stop_reason in ("insufficient_lift", "kappa", "no_bound_or_point",
                                   "start_without_bound_or_point")
        assert out.best.kind in ("LP", "SB", "LAGRANGE")
    # Ohne Zeitbudget: kein Oracle-Fortschritt, aber der klassische Rückfall bleibt
    w.time_left = lambda: 0.0
    lp = solve_copy_lp(w.lp, 0, y0, 60, w.counters)
    out = local_search(w, 0, y0, "no-time", lp, lp.cut(w.model_hash))
    assert out.best is not None and out.best.value_at_anchor() >= lp.certified_value - 1e-9
    w.env.dispose()
