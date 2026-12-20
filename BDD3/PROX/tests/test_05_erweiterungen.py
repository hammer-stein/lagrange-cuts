"""Erweiterungen E1–E3 (S7; B7.2–B7.5), einzeln und kombiniert."""
import numpy as np
import pytest

from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.data import make_synthetic
from bdd3_cfls.extensions import CandidatePool, e1_select, inner_mip_gap
from bdd3_cfls.oracles import OracleResult, solve_oracle
from bdd3_cfls.results import Config, Status
from conftest import make_workspace
from referenzmodell import binary_points, extensive_form, full_value, transport_value


# --- E1: sichere Fixierung -----------------------------------------------------
def test_e1_auswahl_nur_mit_vorzeichen_und_naehe():
    cfg = Config.build("core", e1=True)
    anchor = np.array([1.0, 0.995, 0.98, 1.0, 1.0])
    lam = np.array([150.0, 100.0, 500.0, -500.0, 99.0])
    assert e1_select(cfg, anchor, lam) == (0, 1)          # kein Absolutbetrag, kein "stark negativ"
    assert e1_select(Config(), anchor, lam) == ()         # im Kern aus


def test_e1_fixierung_aendert_inneren_optimalwert_nicht(rng):
    inst = make_synthetic(n=6, m=8, S=2, seed=6)
    w = make_workspace(inst)
    for _ in range(6):
        lam = rng.normal(0, 200, inst.n)
        fixed = tuple(int(i) for i in rng.choice(inst.n, 2, replace=False))
        lam[list(fixed)] = np.abs(lam[list(fixed)])       # Voraussetzung lambda_i >= 0
        free = solve_oracle(w.oracle, 0, lam, 60, 0.0, w.counters)
        fix = solve_oracle(w.oracle, 0, lam, 60, 0.0, w.counters, fixed)
        assert fix.bound == pytest.approx(free.bound, abs=1e-6)
        assert all(fix.z[i] == 1 for i in fixed)
        # Zustandsreset: nächster Aufruf ohne Fixierung hat wieder [0,1]-Bounds
        again = solve_oracle(w.oracle, 0, lam, 60, 0.0, w.counters)
        assert again.fixed == () and again.bound == pytest.approx(free.bound, abs=1e-6)
        assert w.oracle.model.getAttr("LB", w.oracle.z) == [0.0] * inst.n
    w.env.dispose()


# --- E2: Kandidatenpool --------------------------------------------------------
def test_e2_zaehlung_und_einmalige_bewertung():
    pool = CandidatePool(tau=3)
    a, b = np.array([1, 0, 1, 1]), np.array([1, 1, 0, 1])
    for _ in range(2):
        pool.record(a)
    pool.record(b)
    assert pool.pop_qualified() == []
    pool.record(a)                                        # drittes Vorkommen
    q = pool.pop_qualified()
    assert len(q) == 1 and np.array_equal(q[0], a)
    pool.record(a)                                        # viertes: keine erneute Bewertung
    assert pool.pop_qualified() == []


def test_e2_bewertung_ueber_alle_szenarien_und_sichere_verwerfung():
    inst = make_synthetic(n=5, m=6, S=4, seed=2)
    w = make_workspace(inst)
    pool = CandidatePool(tau=3)
    y = next(binary_points(inst))
    ev = pool.evaluate(w, y, best_ub=np.inf)
    assert ev.complete and len(ev.results) == inst.S
    assert ev.ub == pytest.approx(full_value(inst, y), abs=1e-6)
    ev2 = CandidatePool(3).evaluate(w, y, best_ub=float(inst.f @ y))   # sichere Teilsumme reicht
    assert ev2.discarded and ev2.ub is None
    w.env.dispose()


# --- E3: ungenaue innere Solves --------------------------------------------------
def test_e3_parameter_und_bound_cut(rng):
    assert inner_mip_gap(Config()) == 0.0
    assert inner_mip_gap(Config.build("core", e3=True)) == 0.005
    inst = make_synthetic(n=8, m=10, S=2, seed=12)
    w = make_workspace(inst)
    pts = list(binary_points(inst))
    lam = rng.normal(0, 300, inst.n)
    o = solve_oracle(w.oracle, 1, lam, 60, 0.005, w.counters)
    assert o.bound <= o.incumbent
    cut = o.cut("LAGRANGE", np.ones(inst.n), w.model_hash)
    assert all(cut.value(y) <= transport_value(inst, 1, y) + 1e-6 for y in pts)
    w.env.dispose()


def test_ohne_bound_kein_cut_aber_flaeche():
    res = OracleResult(0, np.zeros(3), (), "time_limit", 0.0, sol_count=1, bound=None,
                       incumbent=5.0, z=np.array([1, 0, 1], np.int8), cx=5.0, point_ok=True)
    assert res.cut("LAGRANGE", np.ones(3), "h") is None


# --- End-to-End: jede Erweiterung einzeln und kombiniert ------------------------
@pytest.mark.parametrize("switches", [dict(e1=True), dict(e2=True), dict(e3=True),
                                      dict(e1=True, e2=True, e3=True)])
@pytest.mark.parametrize("seed", (0, 4))
def test_erweiterungen_end_to_end(switches, seed):
    inst = make_synthetic(n=6, m=8, S=4, seed=seed)
    sm = BDD3Solver(inst, Config.build("core", "correctness", **switches)).run()
    assert sm["status"] == Status.GAP_REACHED
    assert sm["ub"] == pytest.approx(extensive_form(inst)[0], abs=1e-6)
    assert sm["switches"] == {k: switches.get(k.lower(), False) for k in ("E1", "E2", "E3")}
    if switches.get("e2"):
        assert sm["counters"]["e2_pool_vectors"] > 0


# --- [K14] E2 auf der Kommandozeile standardmäßig an; Abweichung im Profilnamen -----
def test_e2_standard_auf_kommandozeile_und_profilname(monkeypatch):
    from bdd3_cfls import cli
    seen = {}
    monkeypatch.setattr(cli, "cmd_run", lambda a: seen.update(e1=a.e1, e2=a.e2, e3=a.e3) or 0)
    cli.main(["run", "cap101"])
    assert seen == {"e1": None, "e2": True, "e3": None}
    cli.main(["run", "cap101", "--no-e2"])
    assert seen["e2"] is False
    assert Config.build("core", e2=True).method.name == "core+E2"
    assert Config.build("core", e2=False).method.name == "core"
    assert Config.build("bdd3_extensions", e1=False).method.name == "bdd3_extensions-E1"
