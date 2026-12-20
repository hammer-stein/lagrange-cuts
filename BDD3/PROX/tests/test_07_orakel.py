"""Orakel [K13]: wahres Optimum als Vergleichswert, Lücken zu LB und UB in Prozent."""
import pytest

from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.data import load_bodur, make_synthetic
from bdd3_cfls.orakel import (Orakel, load_orakel, orakel_gaps, solve_extensive_form,
                              store_orakel, unknown)
from bdd3_cfls.results import Config
from referenzmodell import extensive_form


def test_luecken_einzelwert_und_intervall():
    exakt = Orakel("x", "solver_optimal", 1000.0, 1000.0, "test")
    g = orakel_gaps(exakt, lb=990.0, ub=1020.0)
    assert g["optimum"] == 1000.0
    assert g["gap_lb_prozent"] == pytest.approx(1.0) and g["gap_ub_prozent"] == pytest.approx(2.0)
    breit = Orakel("x", "solver_schranken", 950.0, 1000.0, "test")
    g = orakel_gaps(breit, lb=900.0, ub=1000.0)
    assert g["optimum"] is None
    assert g["gap_lb_prozent"] == [pytest.approx(100 * (1 - 900 / 950), abs=1e-4), pytest.approx(10.0)]
    assert g["gap_ub_prozent"][0] == 0.0
    assert "widerspruch" in orakel_gaps(exakt, lb=1100.0, ub=None)
    leer = orakel_gaps(unknown("x"), 1.0, 2.0)
    assert leer["gap_lb_prozent"] is None and leer["gap_ub_prozent"] is None


@pytest.mark.parametrize("seed", [0, 3])
def test_gesamtmodell_gleich_unabhaengiger_referenz(seed):
    inst = make_synthetic(n=6, m=8, S=4, seed=seed)
    orakel, info = solve_extensive_form(inst, time_limit=60.0)
    assert orakel.status == "solver_optimal"
    assert orakel.value == pytest.approx(extensive_form(inst)[0], abs=1e-6)


def test_speichern_laden_und_fingerabdruck(tmp_path):
    inst = make_synthetic(n=5, m=6, S=3, seed=1)
    path = tmp_path / "orakel.json"
    orakel, info = solve_extensive_form(inst, time_limit=60.0)
    assert store_orakel(orakel, inst.model_hash(), info, path)
    assert not store_orakel(orakel, inst.model_hash(), info, path)       # nicht enger: kein Überschreiben
    geladen = load_orakel(inst, path)
    assert geladen.status == "solver_optimal" and geladen.value == pytest.approx(orakel.value)
    fremd = tmp_path / "fremd.json"                                      # Eintrag zu anderem Modell
    store_orakel(orakel, "anderer_fingerabdruck", info, fremd)
    assert load_orakel(inst, fremd).status == "unbekannt"
    assert load_orakel(inst, tmp_path / "fehlt.json").status == "unbekannt"


def test_zertifikat_hat_vorrang():
    inst, _ = load_bodur("cap101")
    o = load_orakel(inst)
    assert o.status == "zertifiziert" and o.value == pytest.approx(733827.3167666, rel=1e-12)


def test_summary_enthaelt_orakel_und_luecken(tmp_path, monkeypatch):
    import bdd3_cfls.orakel as orakel_modul
    inst = make_synthetic(n=6, m=8, S=4, seed=0)
    path = tmp_path / "orakel.json"
    o, info = solve_extensive_form(inst, time_limit=60.0)
    store_orakel(o, inst.model_hash(), info, path)
    monkeypatch.setattr(orakel_modul, "ORAKEL_FILE", path)
    sm = BDD3Solver(inst, Config.build("core", "correctness")).run()
    g = sm["orakel"]
    assert g["optimum"] == pytest.approx(o.value)
    assert g["gap_lb_prozent"] == pytest.approx(100 * (1 - sm["lb_global"] / o.value), abs=1e-4)
    assert g["gap_ub_prozent"] == pytest.approx(0.0, abs=1e-4)              # correctness: UB = Optimum
    assert "widerspruch" not in g
