"""Branch-and-Cut (B4.6, B4.8, B4.9): Endergebnis, Callback, Lazy-Cuts, Abbrüche."""
import numpy as np
import pytest
from gurobipy import GRB

from bdd3_cfls.algorithm import BDD3Solver, TreeCallback
from bdd3_cfls.data import diagnostic_without_total_capacity, make_synthetic
from bdd3_cfls.models import Master
from bdd3_cfls.results import Config, Deadline, ResourceProfile, Status
from referenzmodell import enumerated_optimum, extensive_form, full_value

SEEDS = range(6)


@pytest.mark.parametrize("seed", SEEDS)
def test_core_gleich_gesamtmodell(seed):
    inst = make_synthetic(n=6, m=8, S=4, seed=seed)
    zstar, _ = extensive_form(inst)
    sm = BDD3Solver(inst, Config.build("core", "correctness")).run()
    assert sm["status"] == Status.GAP_REACHED
    assert sm["ub"] == pytest.approx(zstar, abs=1e-6)
    assert sm["lb_root"] <= sm["lb_global"] <= zstar + 1e-6
    assert full_value(inst, np.array(sm["y_best"], float)) == pytest.approx(sm["ub"], abs=1e-6)


def test_gesamtmodell_gleich_enumeration():
    inst = make_synthetic(n=5, m=6, S=3, seed=9)
    assert extensive_form(inst)[0] == pytest.approx(enumerated_optimum(inst)[0], abs=1e-6)


def test_lazy_cuts_im_baum_bei_kurzer_wurzel():
    inst = make_synthetic(n=8, m=10, S=5, seed=3)
    prof = ResourceProfile("short_root", 60.0, 0.0, 0.0, False)   # Wurzel sofort erschöpft
    sm = BDD3Solver(inst, Config.build("core", resource_profile=prof)).run()
    assert sm["status"] == Status.GAP_REACHED and sm["counters"]["lazy_cuts"] > 0
    assert sm["ub"] == pytest.approx(extensive_form(inst)[0], abs=1e-6)


def test_feas_cuts_end_to_end_ohne_gesamtkapazitaetszeile():
    """Isolierter Diagnosefall: klassische Zulässigkeits-Cuts in Wurzel und Baum."""
    base = make_synthetic(n=6, m=8, S=4, seed=4)
    inst = diagnostic_without_total_capacity(base)
    sm = BDD3Solver(inst, Config.build("core", "correctness")).run()
    assert sm["counters"]["cuts"]["FEAS"] > 0
    assert sm["ub"] == pytest.approx(extensive_form(inst, total_capacity=False)[0], abs=1e-6)


def test_zeitlimit_liefert_nur_geprueft_schranken():
    inst = make_synthetic(n=10, m=14, S=6, seed=8)
    prof = ResourceProfile("tiny", 0.4, 0.2, 0.0, False)
    sm = BDD3Solver(inst, Config.build("core", resource_profile=prof)).run()
    assert sm["status"] in (Status.TIME_LIMIT, Status.GAP_REACHED)
    zstar, _ = extensive_form(inst)
    assert sm["lb_global"] is None or sm["lb_global"] <= zstar + 1e-6
    if sm["ub"] is not None:
        assert full_value(inst, np.array(sm["y_best"], float)) == pytest.approx(sm["ub"], abs=1e-6)


# --- Callback isoliert mit einem Ersatzmodell -------------------------------
class FakeCallbackModel:
    def __init__(self, master, y, theta, fail=False):
        self.master, self.y, self.theta, self.fail = master, y, theta, fail
        self.lazy, self.terminated = [], False

    def cbGetSolution(self, vars_):
        if self.fail:
            raise ValueError("künstlicher Fehler")
        return list(self.y) if vars_ is self.master.y else list(self.theta)

    def cbLazy(self, constr):
        self.lazy.append(constr)

    def terminate(self):
        self.terminated = True


@pytest.fixture
def prepared_solver():
    inst = make_synthetic(n=5, m=6, S=3, seed=1)
    solver = BDD3Solver(inst, Config.build("core", "correctness"))
    solver.deadline = Deadline(60, 60)
    solver._initialize()
    solver.master = Master(inst, solver.env_master, solver.cfg, binary=True)
    yield solver
    solver._dispose()


def test_erneute_lazy_verletzung_wird_nicht_unterdrueckt(prepared_solver):
    sv = prepared_solver
    cb = TreeCallback(sv)
    model = FakeCallbackModel(sv.master, np.ones(sv.inst.n), np.zeros(sv.inst.S))
    cb(model, GRB.Callback.MIPSOL)
    cb(model, GRB.Callback.MIPSOL)                  # derselbe Kandidat erneut
    assert cb.error is None and len(model.lazy) == 2 * sv.inst.S
    assert sv.ub == pytest.approx(full_value(sv.inst, np.ones(sv.inst.n)), abs=1e-6)


def test_callback_ausnahme_beendet_kontrolliert(prepared_solver):
    sv = prepared_solver
    cb = TreeCallback(sv)
    ub_before = sv.ub
    model = FakeCallbackModel(sv.master, None, None, fail=True)
    cb(model, GRB.Callback.MIPSOL)
    assert model.terminated and cb.error.status == Status.NUMERICAL_FAILURE
    assert sv.ub == ub_before


def test_callback_zeitende_uebernimmt_keinen_ungeprueften_kandidaten(prepared_solver):
    sv = prepared_solver
    sv.deadline = Deadline(0.0, 0.0)
    cb = TreeCallback(sv)
    ub_before = sv.ub
    y = np.ones(sv.inst.n); y[0] = 0
    if sv.inst.u @ y < sv.inst.D_max:
        y[0] = 1
    model = FakeCallbackModel(sv.master, y, np.zeros(sv.inst.S))
    cb(model, GRB.Callback.MIPSOL)
    assert model.terminated and cb.error.status == Status.TIME_LIMIT and sv.ub == ub_before
