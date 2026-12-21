"""[K15] Varianten BD/BDD1/BDD3 als Präfix der Wurzelphasen und Paper-Tabellen 5–7."""
from pathlib import Path

import pytest

from bdd3_cfls.algorithm import BDD3Solver
from bdd3_cfls.data import make_synthetic
from bdd3_cfls.orakel import Orakel
from bdd3_cfls.results import Config, ResourceProfile
from bdd3_cfls.tabellen import baue_tabellen, formatiere, wurzel_varianten

ROOT = ResourceProfile("test_root", 60.0, 60.0, 0.0, True)


def _run(variante):
    inst = make_synthetic(n=7, m=9, S=4, seed=2)
    return BDD3Solver(inst, Config.build("core", resource_profile=ROOT, variante=variante)).run()


def test_bdd3_lauf_enthaelt_bd_und_bdd1_als_zwischenstaende():
    sm = _run("BDD3")
    wv = sm["wurzel_varianten"]
    assert list(wv) == ["BD", "BDD1", "BDD3"]
    assert wv["BD"]["lb"] <= wv["BDD1"]["lb"] + 1e-9 <= wv["BDD3"]["lb"] + 2e-9
    assert wv["BD"]["zeit_s"] <= wv["BDD1"]["zeit_s"] <= wv["BDD3"]["zeit_s"]
    assert wv["BDD3"]["lb"] == pytest.approx(sm["lb_root"])


@pytest.mark.parametrize("variante,phasen", [("BD", ["LP"]), ("BDD1", ["LP", "SB"])])
def test_eigenstaendige_variante_gleich_zwischenstand(variante, phasen):
    voll, teil = _run("BDD3"), _run(variante)
    assert list(teil["phases"]) == phasen and teil["variante"] == variante
    assert list(teil["wurzel_varianten"])[-1] == variante
    assert teil["wurzel_varianten"][variante]["lb"] == pytest.approx(voll["wurzel_varianten"][variante]["lb"], abs=1e-9)


def test_unbekannte_variante():
    with pytest.raises(ValueError):
        Config(variante="BDD2")


def test_varianten_luecken_zum_orakel():
    phases = {"LP": {"end": 1.0, "lb_end": 80.0, "ub_end": 120.0, "end_reason": "stagnation"},
              "SB": {"end": 2.0, "lb_end": 90.0, "ub_end": 110.0, "end_reason": "stagnation"}}
    wv = wurzel_varianten(phases, "BDD3", Orakel("x", "solver_optimal", 100.0, 100.0, "t"))
    # Lagrange-Phase nie gelaufen (Lauf vorher beendet): BDD3 endet dort, wo BDD1 endet
    assert list(wv) == ["BD", "BDD1", "BDD3"]
    assert wv["BDD3"]["letzte_phase"] == "SB" and wv["BDD3"]["lb"] == wv["BDD1"]["lb"]
    assert wv["BD"]["gap_lb_prozent"] == pytest.approx(20.0) and wv["BDD1"]["gap_ub_prozent"] == pytest.approx(10.0)


def _fake(inst, gaps, zeit, e2=True):
    wv = {v: {"lb": 0, "ub": 0, "zeit_s": zeit, "ende": "stagnation", "letzte_phase": "",
              "gap_lb_prozent": g, "gap_ub_prozent": g / 10} for v, g in gaps.items()}
    return {"dir": Path(f"20260101-000000_{inst}"), "instance": inst, "resources": "paper_root",
            "profile": "core+E2", "variante": "BDD3", "delta0": 1e-3,
            "summary": {"wurzel_varianten": wv, "switches": {"E2": e2},
                        "phases": {"LAGRANGE": {"end_reason": "stagnation"}}}}


def test_tabellen_gruppenmittel():
    root = {("cap101", "BDD3"): _fake("cap101", {"BD": 20.0, "BDD1": 19.0, "BDD3": 1.0}, 100.0),
            ("cap102", "BDD3"): _fake("cap102", {"BD": 22.0, "BDD1": 21.0, "BDD3": 3.0}, 300.0),
            ("cap111", "BDD3"): _fake("cap111", {"BD": 8.0, "BDD1": 7.0, "BDD3": 0.5}, 200.0)}
    t = baue_tabellen(root, lambda name: None)
    g = t["gruppen"]
    assert g["101–104"]["n"] == 2 and g["101–104"]["BDD3"] == pytest.approx(2.0)
    assert g["111–114"]["BD"] == pytest.approx(8.0) and g["121–124"]["BD"] is None
    assert t["mittel"]["BDD3"]["gap"] == pytest.approx((2.0 + 0.5) / 2)       # Mittel der Gruppenmittel
    assert t["mittel"]["BD"]["zeit"] == pytest.approx(200.0)
    assert t["ub"]["BDD3"] == pytest.approx((0.1 + 0.3 + 0.05) / 3)
    text = formatiere(t, ["q"])
    assert "Tabelle 5" in text and "Tabelle 6" in text and "Tabelle 7" in text
    assert "2,00 (1,03)" in text and "gelöst" not in text and "Hinweis" not in text


def test_cli_variante(monkeypatch):
    from bdd3_cfls import cli
    seen = {}
    monkeypatch.setattr(cli, "cmd_run", lambda a: seen.update(v=a.variante) or 0)
    cli.main(["run", "cap101", "--variante", "BD"])
    assert seen["v"] == "BD"
    cli.main(["run", "cap101"])
    assert seen["v"] == "BDD3"
